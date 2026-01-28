import json
import os
from datetime import datetime

PORTFOLIO_DIR = "data/portfolios"

def get_portfolio_path(username):
    if not os.path.exists(PORTFOLIO_DIR):
        os.makedirs(PORTFOLIO_DIR)
    return os.path.join(PORTFOLIO_DIR, f"{username}.json")

def load_portfolio(username=None):
    """
    Loads user specific file. 
    If Guest (username=None), returns a fresh starter dict.
    """
    # 1. If it's a real user, try to load their file
    if username:
        path = get_portfolio_path(username)
        if os.path.exists(path):
            with open(path, "r") as f:
                return json.load(f)
    
    # 2. If Guest OR User file doesn't exist yet -> Return Starter Account
    return {
        "cash": 100000.0,
        "holdings": {},
        "history": []
    }

def save_portfolio(username, data):
    """
    Saves to disk ONLY if username is provided.
    Guests do not trigger this function.
    """
    if username:
        path = get_portfolio_path(username)
        with open(path, "w") as f:
            json.dump(data, f, indent=4)

def execute_trade(portfolio, ticker, action, quantity, price, asset_type="Stock", option_details=None):
    """
    Takes a portfolio dict in, returns updated dict out.
    """
    ticker = ticker.upper()
    
    # 1. Unique ID Logic
    if asset_type == "Stock":
        symbol = ticker
        display_name = ticker
        trade_cost = price * quantity
    else:
        fmt_date = option_details['expiry']
        otype = option_details['type'].upper()
        strike = option_details['strike']
        symbol = f"{ticker}_{otype}_{strike}_{fmt_date}"
        display_name = f"{ticker} ${strike} {otype} ({fmt_date})"
        trade_cost = price * 100 * quantity

    # 2. BUY Logic
    if action == "BUY":
        if portfolio["cash"] >= trade_cost:
            portfolio["cash"] -= trade_cost
            
            if symbol in portfolio["holdings"]:
                # Average Cost Logic
                curr_qty = portfolio["holdings"][symbol]["qty"]
                curr_avg = portfolio["holdings"][symbol]["avg_cost"]
                
                money_spent_so_far = curr_qty * curr_avg
                new_money_spent = price * quantity if asset_type == "Stock" else price * 100 * quantity
                # Wait, price for option is premium (e.g. 5.00). Total val is 500. 
                # Avg cost stored is usually premium.
                
                # Correct Math:
                # Stock: (10 @ $100) + (10 @ $110) = 20 @ $105
                # Option: (1 @ $5.0) + (1 @ $6.0) = 2 @ $5.5
                
                # Total Cost / Total Units
                total_cost_basis = (curr_qty * curr_avg) + (price * quantity) # Sum of premiums or prices
                new_qty = curr_qty + quantity
                new_avg = total_cost_basis / new_qty
                
                portfolio["holdings"][symbol]["qty"] = new_qty
                portfolio["holdings"][symbol]["avg_cost"] = new_avg
            else:
                portfolio["holdings"][symbol] = {
                    "qty": quantity, 
                    "avg_cost": price, 
                    "type": asset_type,
                    "name": display_name,
                    "ticker": ticker
                }
                if asset_type != "Stock":
                    portfolio["holdings"][symbol]["details"] = option_details
                
            portfolio["history"].append({
                "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "symbol": display_name, "action": "BUY", "qty": quantity, "price": price
            })
            return True, f"Bought {quantity} {display_name}", portfolio
        else:
            return False, "Insufficient Funds", portfolio

    # 3. SELL Logic
    elif action == "SELL":
        if symbol in portfolio["holdings"] and portfolio["holdings"][symbol]["qty"] >= quantity:
            portfolio["cash"] += trade_cost
            portfolio["holdings"][symbol]["qty"] -= quantity
            
            if portfolio["holdings"][symbol]["qty"] == 0:
                del portfolio["holdings"][symbol]
                
            portfolio["history"].append({
                "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "symbol": display_name, "action": "SELL", "qty": quantity, "price": price
            })
            return True, f"Sold {quantity} {display_name}", portfolio
        else:
            return False, "Not enough holdings", portfolio

    return False, "Invalid Action", portfolio