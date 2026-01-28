import streamlit as st
import pandas as pd
from datetime import datetime
from src.market_data import get_stock_data, get_batch_data
from src.rag_chain import get_trade_advice, scan_market
from src.portfolio import load_portfolio, save_portfolio, execute_trade
from src.auth import create_user, verify_login
from src.options_math import black_scholes, solve_iv

st.set_page_config(page_title="TradeValidator Pro", page_icon="📈", layout="wide")

# =========================================================
# 🛠️ FIX 1: AUTO-LOGIN (PERSISTENCE)
# =========================================================
# Check URL for username (This keeps you logged in on refresh)
if "username" in st.query_params:
    saved_user = st.query_params["username"]
    # Only auto-login if not already initialized
    if "user_status" not in st.session_state or st.session_state.user_status == "logged_out":
        st.session_state.user_status = "logged_in"
        st.session_state.username = saved_user
        st.session_state.portfolio_data = load_portfolio(saved_user)

# --- SESSION STATE INITIALIZATION ---
if "user_status" not in st.session_state:
    st.session_state.user_status = "logged_out"
if "username" not in st.session_state:
    st.session_state.username = None
if "portfolio_data" not in st.session_state:
    st.session_state.portfolio_data = None
if "analyzed" not in st.session_state:
    st.session_state.analyzed = False
if "market_data" not in st.session_state:
    st.session_state.market_data = None
if "option_details" not in st.session_state:
    st.session_state.option_details = None
if "ai_advice" not in st.session_state:
    st.session_state.ai_advice = None

# --- SIDEBAR LOGOUT ---
if st.session_state.user_status != "logged_out":
    with st.sidebar:
        st.write(f"👤 **{st.session_state.username if st.session_state.username else 'Guest User'}**")
        if st.button("🚪 Logout / Exit"):
            # 1. Clear URL Param
            st.query_params.clear()
            # 2. Clear Session
            st.session_state.user_status = "logged_out"
            st.session_state.username = None
            st.session_state.portfolio_data = None
            st.rerun()

# =========================================================
# VIEW 1: LOGIN / REGISTER SCREEN
# =========================================================
if st.session_state.user_status == "logged_out":
    st.title("🔐 TradeValidator Login")
    
    tab_login, tab_signup, tab_guest = st.tabs(["Login", "Sign Up", "Guest Mode"])
    
    with tab_login:
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.button("Login"):
            success, msg = verify_login(username, password)
            if success:
                st.session_state.user_status = "logged_in"
                st.session_state.username = username
                st.session_state.portfolio_data = load_portfolio(username)
                
                # SAVE TO URL (The Magic Fix)
                st.query_params["username"] = username
                
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    with tab_signup:
        new_user = st.text_input("Choose Username")
        new_pass = st.text_input("Choose Password", type="password")
        if st.button("Create Account"):
            success, msg = create_user(new_user, new_pass)
            if success:
                st.success(msg)
            else:
                st.error(msg)
                
    with tab_guest:
        st.info("⚠️ Guest Mode: Your portfolio will disappear when you close the browser.")
        if st.button("Continue as Guest"):
            st.session_state.user_status = "guest"
            st.session_state.username = None
            st.session_state.portfolio_data = load_portfolio(None) 
            st.rerun()

    st.stop()

# =========================================================
# VIEW 2: MAIN APP
# =========================================================

st.title("📈 TradeValidator Pro")

tab1, tab2, tab3 = st.tabs(["🧮 Calculator", "🚀 Scanner", "💼 Paper Trading"])

# --- TAB 1: CALCULATOR ---
with tab1:
    st.write("### Deep Dive Analysis")
    col1, col2 = st.columns([1, 3])
    with col1:
        ticker = st.text_input("Ticker Symbol", "META").upper()
    with col2:
        mode = st.radio("Asset Type", ["Stock Shares", "Options Contract"], horizontal=True)

    current_option_details = None
    if mode == "Options Contract":
        with st.expander("📝 Option Contract Details", expanded=True):
            type_col, _ = st.columns([1, 2])
            option_type = type_col.radio("Contract Type", ["Call", "Put"], horizontal=True)
            c1, c2, c3 = st.columns(3)
            strike = c1.number_input("Strike Price ($)", value=650.0, step=0.5)
            premium = c2.number_input("Premium", value=5.00, step=0.05)
            expiry_date = c3.date_input("Expiration Date")
            total_cost = premium * 100
            breakeven = strike + premium if option_type == "Call" else strike - premium
            today = datetime.now().date()
            dte = (expiry_date - today).days
            st.caption(f"📉 **Total Risk:** ${total_cost:,.2f} | ⏳ **Time Left:** {dte} Days")
            current_option_details = {
                "type": option_type, "strike": strike, "premium": premium,
                "total_cost": total_cost, "breakeven": breakeven, "dte": dte, "expiry": expiry_date.strftime("%Y-%m-%d")
            }

    if st.button("Analyze Trade", key="btn_manual"):
        if ticker:
            with st.spinner(f"Fetching data for {ticker}..."):
                data = get_stock_data(ticker)
                if data:
                    advice = get_trade_advice(ticker, data, current_option_details)
                    st.session_state.market_data = data
                    st.session_state.option_details = current_option_details
                    st.session_state.ai_advice = advice
                    st.session_state.analyzed = True
                else:
                    st.error("Could not fetch data.")

    if st.session_state.analyzed and st.session_state.market_data:
        market_data = st.session_state.market_data
        opt_details = st.session_state.option_details 
        m1, m2, m3 = st.columns(3)
        m1.metric("Current Price", f"${market_data['price']}")
        m2.metric("RSI (14)", market_data['rsi'])
        m3.metric("Volume", f"{market_data['volume']:,}")
        
        if opt_details:
            st.divider()
            st.subheader(f"⚠️ {opt_details['type']} Option Analysis")
            price = market_data['price']
            
            # Profit Simulator
            st.markdown("#### 💰 Profit Simulator (Black-Scholes)")
            sim_col1, sim_col2 = st.columns(2)
            target_date = sim_col2.date_input("Target Date", value=datetime.now().date())
            sim_price = sim_col1.slider("Target Stock Price ($)", 
                                        min_value=float(int(price * 0.5)), 
                                        max_value=float(int(price * 1.5)), 
                                        value=float(price),
                                        step=0.10)

            today = datetime.now().date()
            expiry_dt = datetime.strptime(opt_details['expiry'], "%Y-%m-%d").date()
            days_remaining = (expiry_dt - target_date).days
            T_years = max(days_remaining / 365.0, 0.001)
            T_current = max((expiry_dt - today).days / 365.0, 0.001)

            try:
                implied_vol = solve_iv(
                    market_price=opt_details['premium'],
                    S=price, K=opt_details['strike'], T=T_current, r=0.045, option_type=opt_details['type']
                )
                theoretical_price = black_scholes(
                    S=sim_price, K=opt_details['strike'], T=T_years, r=0.045, sigma=implied_vol, option_type=opt_details['type']
                )
                new_val = theoretical_price * 100
                profit = new_val - opt_details['total_cost']
                roi = (profit / opt_details['total_cost']) * 100 if opt_details['total_cost'] > 0 else 0

                s1, s2, s3 = st.columns(3)
                s1.metric("Target Price", f"${sim_price:.2f}")
                s2.metric("Projected P&L", f"${profit:,.2f}", delta=f"{roi:.1f}%")
                s3.metric("Est. Contract Value", f"${new_val:,.2f}")
            except Exception as e:
                st.error(f"Error: {e}")

        st.write("### 🤖 AI Verdict")
        st.markdown(st.session_state.ai_advice)

# --- TAB 2: SCANNER ---
with tab2:
    st.write("### ⚡ Live Market Scanner")
    default_tickers = "NVDA, TSLA, AAPL, AMD, MSFT, COIN, PLTR, META"
    user_tickers = st.text_area("Watchlist", default_tickers)
    ticker_list = [t.strip().upper() for t in user_tickers.split(",")]
    
    if st.button("🚀 Scan Market Now"):
        with st.spinner("Scanning..."):
            batch_data = get_batch_data(ticker_list)
            if batch_data:
                results = scan_market(batch_data)
                final_display = []
                for r in results:
                    market_info = next((item for item in batch_data if item["ticker"] == r["ticker"]), None)
                    if market_info:
                        final_display.append({
                            "Ticker": r["ticker"], "Price": f"${market_info['price']}",
                            "RSI": market_info['rsi'], "Verdict": r["verdict"], "Reason": r["reason"]
                        })
                df = pd.DataFrame(final_display)
                def color_row(val): return f'color: {"green" if val=="BUY" else "red" if val=="SELL" else "orange"}; font-weight: bold'
                st.dataframe(df.style.map(color_row, subset=['Verdict']), use_container_width=True, hide_index=True)

# --- TAB 3: PORTFOLIO (With Refresh) ---
with tab3:
    col_header, col_refresh = st.columns([4, 1])
    col_header.write("### 💼 Paper Trading Portfolio")
    
    # 🛠️ FIX 2: REFRESH BUTTON
    # This reruns the script, fetches fresh data, and updates P&L instantly.
    if col_refresh.button("🔄 Refresh Data"):
        st.rerun()
    
    pf = st.session_state.portfolio_data
    col1, col2, col3 = st.columns(3)
    col2.metric("Cash Balance", f"${pf['cash']:,.2f}")

    if pf["holdings"]:
        # Fetch Live Data
        unique_tickers = list(set([h['ticker'] for k, h in pf['holdings'].items()]))
        live_data = get_batch_data(unique_tickers)
        market_map = {d['ticker']: d for d in live_data} if live_data else {}
        
        total_equity = pf['cash']
        holdings_display = []
        
        for symbol_key, data in pf['holdings'].items():
            qty = data['qty']
            avg = data['avg_cost']
            atype = data.get('type', 'Stock')
            ticker_base = data.get('ticker', symbol_key)
            
            m_data = market_map.get(ticker_base, {})
            curr_price = m_data.get('price', 0)
            curr_vol = m_data.get('volatility', 0.5)
            
            if atype == "Stock":
                market_val = qty * curr_price
                pnl = market_val - (qty * avg)
                live_price_display = f"${curr_price:.2f}"
            else:
                # Black-Scholes Valuation
                details = data.get('details', {})
                strike = details.get('strike', 0)
                otype = details.get('type', 'Call')
                expiry = details.get('expiry', datetime.now().strftime("%Y-%m-%d"))
                
                today_dt = datetime.now().date()
                expiry_dt = datetime.strptime(expiry, "%Y-%m-%d").date()
                T_years = max((expiry_dt - today_dt).days / 365.0, 0.001)
                
                try:
                    est_premium = black_scholes(curr_price, strike, T_years, 0.045, curr_vol, otype)
                    market_val = qty * est_premium * 100
                    pnl = market_val - (qty * avg * 100)
                    live_price_display = f"${est_premium:.2f}"
                except:
                    market_val = 0
                    pnl = 0
                    live_price_display = "Error"

            total_equity += market_val
            cost_basis = qty * avg * (100 if atype != "Stock" else 1)
            pnl_pct = (pnl / cost_basis) * 100 if cost_basis != 0 else 0
            
            holdings_display.append({
                "Asset": data.get('name', symbol_key), "Type": atype, "Qty": qty,
                "Avg Cost": f"${avg:.2f}", "Live Price": live_price_display,
                "Market Val": f"${market_val:,.2f}", "P&L ($)": pnl, "P&L (%)": f"{pnl_pct:.1f}%"
            })
            
        col1.metric("Total Equity", f"${total_equity:,.2f}", delta=f"{(total_equity - 100000)/100000 * 100:.2f}%")
        st.divider()
        st.write("#### 📊 Current Holdings")
        df_h = pd.DataFrame(holdings_display)
        def color_pnl(val): return f'color: {"green" if val > 0 else "red"}; font-weight: bold'
        st.dataframe(df_h.style.map(color_pnl, subset=['P&L ($)']).format({"P&L ($)": "${:.2f}"}), use_container_width=True, hide_index=True)
    else:
        col1.metric("Total Equity", f"${pf['cash']:,.2f}")

    st.divider()
    st.write("#### ⚡ Place New Trade")
    t_mode = st.radio("Asset Class", ["Stock", "Option"], horizontal=True, key="trade_mode")
    c1, c2, c3 = st.columns(3)
    t_ticker = c1.text_input("Ticker", "NVDA", key="t_tick").upper()
    t_action = c2.selectbox("Action", ["BUY", "SELL"], key="t_act")
    t_qty = c3.number_input("Quantity", 1, 100, 1, key="t_qty")

    trade_price = 0.0
    op_details = None
    if t_mode == "Stock":
        quote = get_stock_data(t_ticker)
        est_price = quote['price'] if quote else 0.0
        trade_price = st.number_input("Execution Price", value=est_price)
    else:
        oc1, oc2, oc3 = st.columns(3)
        o_type = oc1.selectbox("Type", ["Call", "Put"])
        o_strike = oc2.number_input("Strike", value=100.0, step=0.5)
        o_exp = oc3.date_input("Expiry")
        trade_price = st.number_input("Premium", value=2.50)
        op_details = {"type": o_type, "strike": o_strike, "expiry": o_exp.strftime("%Y-%m-%d")}

    if st.button("Confirm Order", type="primary"):
        success, msg, new_pf = execute_trade(pf, t_ticker, t_action, t_qty, trade_price, t_mode, op_details)
        if success:
            st.session_state.portfolio_data = new_pf
            if st.session_state.user_status == "logged_in":
                save_portfolio(st.session_state.username, new_pf)
            st.success(f"✅ {msg}")
            st.rerun()
        else:
            st.error(f"❌ {msg}")
            
    with st.expander("📜 History"):
        if pf["history"]:
            st.dataframe(pd.DataFrame(pf["history"]).sort_values(by="date", ascending=False), use_container_width=True, hide_index=True)