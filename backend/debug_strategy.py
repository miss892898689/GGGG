
import sys
import os

# Assuming running from backend folder
sys.path.append(os.getcwd())

from stock_data import fetch_real_market_data
from strategies import RealMarketStrategy

def debug():
    print("Fetching real market data (300)...")
    raw_stocks = fetch_real_market_data(300)
    print(f"Fetched {len(raw_stocks)} stocks.")
    
    if len(raw_stocks) == 0:
        print("No stocks fetched! API issue?")
        return

    strategy = RealMarketStrategy()
    
    print("Sample stock[0]:", raw_stocks[0])
    
    results = strategy.evaluate_batch(raw_stocks)
    print(f"Evaluated results: {len(results)}")
    
    if len(results) == 0:
        print("No results! Checking why...")
        s = raw_stocks[0]
        print(f"Sample Stock: {s}")
        print(f"Price check (price*100 > 500000): {s['price']*100 > 500000}")
        print(f"Amplitude check (amp < 3): {s['amplitude'] < 3}")
        res = strategy.evaluate(s)
        print(f"Evaluation result: {res}")
            
    else:
        print("Top 3 results:")
        for s in results[:3]:
            print(f"{s['name']} ({s['code']}): Score {s['score']}, Reason: {s.get('recommendation_reason')}")

if __name__ == "__main__":
    debug()
