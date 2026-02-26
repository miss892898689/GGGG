
import os
import sys
import json
import time
from datetime import datetime

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from strategies import RealMarketStrategy, SmallCapitalStrategy
from stock_data import fetch_real_market_data
from server import SECTOR_KEYWORDS, get_sector_by_name

def test_daily_generation():
    print("Testing Daily Recommendation Generation...")
    
    # 1. Fetch Data
    print("Fetching data...")
    try:
        raw_stocks = fetch_real_market_data(300) # Increase count to improve hot stock coverage
        print(f"Fetched {len(raw_stocks)} stocks.")
    except Exception as e:
        print(f"Error fetching: {e}")
        return

    # 2. Real Active Strategy
    print("Running RealMarketStrategy...")
    try:
        strategy_real = RealMarketStrategy()
        real_results = strategy_real.evaluate_batch(raw_stocks)
        print(f"Real Active Recommendations: {len(real_results)}")
        
        for stock in real_results:
            concept = get_sector_by_name(stock['name'], SECTOR_KEYWORDS)
            if concept == "Others": 
                concept = stock.get('industry', '其他')
            print(f"  - {stock['name']} ({stock['code']}): {concept} | Risk: {stock.get('risk_level', 'N/A')}")
            
    except Exception as e:
        print(f"Error in RealMarketStrategy: {e}")
        import traceback
        traceback.print_exc()

    # 3. Small Capital Strategy
    print("Running SmallCapitalStrategy...")
    try:
        strategy_small = SmallCapitalStrategy()
        hot_stocks = strategy_small.recommend_hot_stocks(raw_stocks)
        print(f"Hot Stock Recommendations: {len(hot_stocks)}")
        
        for stock in hot_stocks:
            suffix_flag = 'analysis_summary_suffix' in stock
            print(f"  - {stock['name']} ({stock['code']}): 价 {stock.get('latest_price')} | 换手 {stock.get('turnover_rate')}% | 分数 {stock.get('score')} | 附注 {'有' if suffix_flag else '无'}")
            
    except Exception as e:
        print(f"Error in SmallCapitalStrategy: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_daily_generation()
