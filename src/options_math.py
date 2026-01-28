import math
from scipy.stats import norm
import datetime

def black_scholes(S, K, T, r, sigma, option_type="Call"):
    """
    S: Current Stock Price
    K: Strike Price
    T: Time to Maturity (in years)
    r: Risk-free Interest Rate (decimal, e.g., 0.05)
    sigma: Implied Volatility (decimal, e.g., 0.50)
    option_type: "Call" or "Put"
    """
    try:
        # Avoid division by zero for very short expirations
        if T <= 0:
            return max(0, S - K) if option_type == "Call" else max(0, K - S)
            
        d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
        d2 = d1 - sigma * math.sqrt(T)
        
        if option_type == "Call":
            price = S * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
        else:
            price = K * math.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)
        return price
    except Exception as e:
        print(f"BS Error: {e}")
        return 0.0

def solve_iv(market_price, S, K, T, r, option_type="Call"):
    """
    Back-solves Implied Volatility (IV) from the current market premium.
    Uses a simple binary search.
    """
    low = 0.01
    high = 5.0
    
    # Quick check if price is below intrinsic (impossible IV)
    intrinsic = max(0, S - K) if option_type == "Call" else max(0, K - S)
    if market_price <= intrinsic:
        return 0.01

    for _ in range(20): # 20 iterations is enough for precision
        mid = (low + high) / 2
        est = black_scholes(S, K, T, r, mid, option_type)
        if est < market_price:
            low = mid
        else:
            high = mid
            
    return mid