
import sys
import os

# Add current directory to path so we can import backend modules
sys.path.append(os.getcwd())

from backend.stock_data import fetch_real_market_data
from backend.strategies import RealMarketStrategy

def debug():
    print("Fetching real market data (300)...")
    raw_stocks = fetch_real_market_data(300)
    print(f"Fetched {len(raw_stocks)} stocks.")
    
    strategy = RealMarketStrategy()
    
    # We can inspect evaluate_batch logic by copying it or trusting it works
    # Let's just call it and see result
    results = strategy.evaluate_batch(raw_stocks)
    print(f"Evaluated results: {len(results)}")
    
    if len(results) == 0:
        print("No results! Checking why...")
        # Check one stock manually
        if len(raw_stocks) > 0:
            s = raw_stocks[0]
            print(f"Sample Stock: {s}")
            print(f"Price check (price*100 > 500000): {s['price']*100 > 500000}")
            print(f"Amplitude check (amp < 3): {s['amplitude'] < 3}")
            res = strategy.evaluate(s)
            print(f"Evaluation result: {res}")
            
    else:
        print("Top 3 results:")
        for s in results[:3]:
            print(f"{s['name']} ({s['code']}): Score {s['score']}, Amp5 {s.get('recommendation_reason')}")

if __name__ == "__main__":
    debug()
