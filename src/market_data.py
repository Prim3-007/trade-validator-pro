import yfinance as yf
import pandas as pd
import numpy as np

def get_stock_data(ticker_symbol):
    try:
        stock = yf.Ticker(ticker_symbol)
        # Fetch 3 months to get a stable volatility reading
        df = stock.history(period="3mo")
        
        if df.empty:
            return None
            
        current_price = df['Close'].iloc[-1]
        
        # 1. Calculate RSI (14-day)
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        current_rsi = rsi.iloc[-1]
        
        # 2. Calculate Annualized Volatility (Sigma) for Black-Scholes
        # Log returns -> std dev -> annualized
        log_returns = np.log(df['Close'] / df['Close'].shift(1))
        # 252 trading days in a year
        volatility = log_returns.std() * np.sqrt(252)
        
        return {
            "ticker": ticker_symbol,
            "price": round(current_price, 2),
            "rsi": round(current_rsi, 2),
            "volatility": round(volatility, 4), # e.g., 0.45 for 45% IV
            "volume": df['Volume'].iloc[-1]
        }
    except Exception as e:
        print(f"Error fetching {ticker_symbol}: {e}")
        return None

def get_batch_data(tickers):
    """Fetch data for multiple tickers at once"""
    results = []
    for t in tickers:
        data = get_stock_data(t)
        if data:
            results.append(data)
    return results