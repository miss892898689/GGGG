import urllib.request
import urllib.parse
import json
import statistics

def fetch_history_data(code):
    """
    Fetches 3-month daily K-line data from Eastmoney using urllib.
    """
    # Eastmoney K-line API
    # secid: 1.600xxx (SH), 0.002xxx (SZ). Need to map code.
    secid = f"1.{code}" if code.startswith('6') else f"0.{code}"
    base_url = "http://push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        "secid": secid,
        "ut": "fa5fd1943c7b386f172d6893dbfba10b",
        "fields1": "f1,f2,f3,f4,f5,f6",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
        "klt": "101", # Daily
        "fqt": "1", # Forward adjusted
        "end": "20500101",
        "lmt": "60" # Last 60 days (~3 months trading days)
    }
    
    query_string = urllib.parse.urlencode(params)
    url = f"{base_url}?{query_string}"
    
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            res = json.loads(response.read().decode('utf-8'))
            
        if not res or 'data' not in res or not res['data'] or 'klines' not in res['data']:
            return []
        # Parse: "date,open,close,high,low,vol,amount,..."
        klines = []
        for line in res['data']['klines']:
            parts = line.split(',')
            klines.append({
                "date": parts[0],
                "close": float(parts[2]),
                "high": float(parts[3]),
                "low": float(parts[4])
            })
        return klines
    except Exception as e:
        print(f"Error fetching history for {code}: {e}")
        return []

def run_backtest():
    print("Running Real Market Strategy Backtest (3-Month Verification)...")
    print("-" * 50)
    
    # 1. Fetch Current Recommendations (Simulate Backend Call)
    # We import the strategy logic directly to avoid server dependency
    import sys
    import os
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))
    from stock_data import fetch_real_market_data
    from strategies import RealMarketStrategy
    
    print("Fetching real market data...")
    raw_stocks = fetch_real_market_data(100)
    strategy = RealMarketStrategy()
    
    recommendations = []
    for stock in raw_stocks:
        res = strategy.evaluate(stock)
        if res['passed']:
            stock.update(res)
            recommendations.append(stock)
            
    recommendations.sort(key=lambda x: x['score'], reverse=True)
    top_picks = recommendations[:10]
    
    print(f"Top {len(top_picks)} Recommended Stocks Identified.")
    
    # 2. Analyze Historical Performance
    total_return = 0
    max_drawdowns = []
    win_days = 0
    total_days = 0
    
    print(f"{'Code':<10} {'Name':<10} {'3M Change':<10} {'Max Drawdown':<15}")
    print("-" * 50)
    
    for stock in top_picks:
        history = fetch_history_data(stock['code'])
        if not history:
            print(f"{stock['code']} - No History Data")
            continue
            
        start_price = history[0]['close']
        end_price = history[-1]['close']
        change = (end_price - start_price) / start_price * 100
        
        # Max Drawdown
        high_price = history[0]['high']
        max_dd = 0
        
        for day in history:
            if day['high'] > high_price:
                high_price = day['high']
            dd = (high_price - day['low']) / high_price
            if dd > max_dd:
                max_dd = dd
            
        total_return += change
        max_drawdowns.append(max_dd)
        
        print(f"{stock['code']:<10} {stock['name']:<10} {change:>9.2f}% {max_dd:>14.2%}")
        
    print("-" * 50)
    avg_return = total_return / len(top_picks) if top_picks else 0
    avg_dd = statistics.mean(max_drawdowns) if max_drawdowns else 0
    
    print(f"Strategy 3-Month Backtest Summary:")
    print(f"Average Return: {avg_return:.2f}%")
    print(f"Average Max Drawdown: {avg_dd:.2%}")
    
    # Win Rate: Positive Return Stocks
    positive_stocks = [x for x in top_picks if fetch_history_data(x['code']) and (fetch_history_data(x['code'])[-1]['close'] > fetch_history_data(x['code'])[0]['close'])]
    win_rate = len(positive_stocks) / len(top_picks) if top_picks else 0
    print(f"Win Rate (Positive Return Stocks): {win_rate:.1%}")
    
    if avg_return > 0 and avg_dd < 0.20:
        print("✅ Strategy Verification Passed: Positive momentum with controlled risk.")
    else:
        print("⚠️ Strategy Verification Warning: High volatility or negative return.")

if __name__ == "__main__":
    run_backtest()
