
import sys
import os
import urllib.request
import urllib.parse
import json
import time

# Add current directory to path
sys.path.append(os.getcwd())

def get_5day_amplitude_debug(code):
    secid = f"1.{code}" if code.startswith('6') else f"0.{code}"
    # Try HTTPS and different hosts
    urls = [
        "http://push2.eastmoney.com/api/qt/stock/kline/get",
        "https://push2.eastmoney.com/api/qt/stock/kline/get"
    ]
    
    for url in urls:
        print(f"Trying URL: {url}")
        params = {
            "secid": secid,
            "ut": "fa5fd1943c7b386f172d6893dbfba10b",
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
            "klt": "101", # Daily
            "fqt": "1",
            "end": "20500101",
            "lmt": "5" # Last 5 days
        }
        
        query = urllib.parse.urlencode(params)
        full_url = f"{url}?{query}"
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Referer": "http://quote.eastmoney.com/"
        }
        
        try:
            req = urllib.request.Request(full_url, headers=headers)
            with urllib.request.urlopen(req, timeout=5) as response:
                data = response.read().decode('utf-8')
                res = json.loads(data)
                
            if not res or 'data' not in res:
                print(f"Failed with {url}: No data")
                continue
                
            klines = res['data']['klines']
            if not klines:
                print(f"Failed with {url}: Empty klines")
                continue
                
            highs = [float(k.split(',')[3]) for k in klines]
            lows = [float(k.split(',')[4]) for k in klines]
            
            max_high = max(highs)
            min_low = min(lows)
            amplitude = (max_high - min_low) / min_low * 100
            print(f"Success with {url}! 5-day Amplitude: {amplitude:.2f}%")
            return amplitude

        except Exception as e:
            print(f"Error with {url}: {e}")
            
    return 0

if __name__ == "__main__":
    # Test with a few stocks
    codes = ["600519", "000001", "300059"]
    for code in codes:
        print(f"Testing {code}...")
        get_5day_amplitude_debug(code)
        time.sleep(1)
