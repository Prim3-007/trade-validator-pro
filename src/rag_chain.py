import os
import json
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

# Initialize DB once to save speed
persist_directory = "vectorstore/"
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vector_db = Chroma(persist_directory=persist_directory, embedding_function=embeddings)

def get_trade_advice(ticker, market_data, option_details=None):
    # --- YOUR EXISTING LOGIC FOR TAB 1 ---
    query = "Options Strategy Theta Breakeven" if option_details else "Stock Entry RSI"
    docs = vector_db.similarity_search(query, k=3)
    context_text = "\n\n".join([doc.page_content for doc in docs])
    
    llm = ChatOpenAI(model="gpt-4o", temperature=0)
    
    if option_details:
        # LOGIC SWITCH FOR CALL vs PUT
        if option_details['type'] == "Call":
            rsi_logic = "If RSI > 70, warn that upside is limited (Overbought). Ideal is < 30."
            be_logic = "Stock must RISE to reach breakeven."
        else:
            rsi_logic = "If RSI < 30, warn that downside is limited (Oversold). Buying Puts here is risky. Ideal is > 70."
            be_logic = "Stock must DROP to reach breakeven."

        prompt_text = f"""
        You are a Risk Manager.
        STRATEGY CONTEXT: {{context}}
        
        TRADE SETUP:
        - Ticker: {{ticker}} (Price: ${{price}}, RSI: {{rsi}})
        - Type: {{type}} Option
        - Breakeven: ${{breakeven}}
        - DTE: {{dte}} days
        
        CRITICAL CHECKS:
        1. THETA: If DTE < 30, warn about time decay.
        2. RSI CHECK: {rsi_logic}
        3. REALITY CHECK: {be_logic} Is the required move realistic?
        
        VERDICT (BUY / PASS / RISKY):
        """
        
        input_data = {
            "context": context_text,
            "ticker": ticker,
            "price": market_data['price'],
            "rsi": market_data['rsi'],
            "type": option_details['type'],
            "breakeven": option_details['breakeven'],
            "dte": option_details['dte']
        }
    else:
        prompt_text = """
        You are a Financial Strategy Expert.
        STRATEGY RULES: {context}
        CURRENT DATA: {ticker} Price: ${price}, RSI: {rsi}
        VERDICT (BUY / WAIT / SELL):
        """
        input_data = {
            "context": context_text,
            "ticker": ticker,
            "price": market_data['price'],
            "rsi": market_data['rsi']
        }

    prompt = ChatPromptTemplate.from_template(prompt_text)
    chain = prompt | llm
    return chain.invoke(input_data).content

def scan_market(batch_data):
    """
    NEW FUNCTION FOR TAB 2: Analyzes a list of stocks
    """
    docs = vector_db.similarity_search("RSI Entry Signal Buy Sell", k=2)
    rules = "\n".join([doc.page_content for doc in docs])
    
    llm = ChatOpenAI(model="gpt-4o", temperature=0)
    
    prompt_text = """
    You are a Trading Algo. 
    STRATEGY RULES:
    {rules}
    
    MARKET DATA LIST:
    {market_data}
    
    TASK:
    For EACH stock, determine a strict VERDICT (BUY, SELL, or WAIT).
    - BUY only if RSI matches the strategy (e.g., < 0.25 or Oversold).
    - SELL if RSI is Overbought.
    - WAIT if neutral.
    
    OUTPUT FORMAT (Python List of Dicts):
    [
        {{"ticker": "TICKER", "verdict": "BUY", "reason": "RSI is 0.20"}},
        ...
    ]
    Return ONLY the JSON list. No markdown.
    """
    
    prompt = ChatPromptTemplate.from_template(prompt_text)
    chain = prompt | llm
    
    data_str = "\n".join([f"{d['ticker']}: Price ${d['price']}, RSI {d['rsi']}" for d in batch_data])
    
    response = chain.invoke({"rules": rules, "market_data": data_str})
    
    try:
        content = response.content.replace("```json", "").replace("```", "").strip()
        return json.loads(content)
    except:
        return []