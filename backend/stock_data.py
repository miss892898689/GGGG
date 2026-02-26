import urllib.request
import urllib.parse
import json
import random
import time

def fetch_real_market_data(count=100):
    """
    Fetches real-time A-share market data from Eastmoney.
    Returns a list of stock dictionaries with key metrics.
    """
    base_url = "http://push2.eastmoney.com/api/qt/clist/get"
    # fs=m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23 covers Shanghai/Shenzhen A-shares
    # fields: f7=amplitude (daily), f100=industry
    params = {
        "pn": "1",
        "pz": str(count),
        "po": "1", 
        "np": "1",
        "ut": "bd1d9ddb04089700cf9c27f6f7426281",
        "fltt": "2",
        "invt": "2",
        "fid": "f3", # Sort by Change Percent
        "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23",
        "fields": "f12,f14,f2,f3,f4,f5,f6,f7,f8,f9,f23,f62,f100,f115" 
    }
    
    query_string = urllib.parse.urlencode(params)
    url = f"{base_url}?{query_string}"
    
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode('utf-8'))
        
        if not data or 'data' not in data or 'diff' not in data['data']:
            print("Eastmoney API returned no data.")
            return []
            
        raw_list = data['data']['diff']
        stocks = []
        
        for item in raw_list:
            if item['f2'] == '-' or item['f9'] == '-': 
                continue
                
            stock = {
                "code": item['f12'],
                "name": item['f14'],
                "price": float(item['f2']),
                "change_percent": float(item['f3']),
                "amplitude": float(item['f7']) if item['f7'] != '-' else 0, # Daily amplitude
                "pe_ttm": float(item['f9']) if item['f9'] != '-' else 0,
                "pb": float(item['f23']) if item['f23'] != '-' else 0,
                "turnover_rate": float(item['f8']) if item['f8'] != '-' else 0,
                "net_inflow": float(item['f62']) if item['f62'] != '-' else 0,
                "industry": item['f100'] if item['f100'] != '-' else "通用设备"
            }
            stocks.append(stock)
            
        return stocks
        
    except Exception as e:
        print(f"Error fetching real market data: {e}")
        return []

def get_5day_amplitude(code):
    """
    Check if stock's 5-day amplitude > 8%.
    Since we can't easily fetch history for all, we fetch simplified K-line for a single stock.
    Returns: float (amplitude %)
    """
    secid = f"1.{code}" if code.startswith('6') else f"0.{code}"
    # Add delay to avoid rate limiting
    time.sleep(0.1)
    
    url = "http://push2his.eastmoney.com/api/qt/stock/kline/get"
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
    
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        query = urllib.parse.urlencode(params)
        req = urllib.request.Request(f"{url}?{query}", headers=headers)
        with urllib.request.urlopen(req, timeout=5) as response:
            res = json.loads(response.read().decode('utf-8'))
            
        if not res or 'data' not in res or not res['data'] or 'klines' not in res['data']:
            return 0
            
        klines = res['data']['klines']
        if not klines:
            return 0
            
        # Parse High/Low from last 5 days
        highs = []
        lows = []
        for line in klines:
            parts = line.split(',')
            highs.append(float(parts[3]))
            lows.append(float(parts[4]))
            
        max_high = max(highs)
        min_low = min(lows)
        
        if min_low == 0: return 0
        
        amp = (max_high - min_low) / min_low * 100
        return amp
        
    except Exception as e:
        print(f"Error checking 5-day amp for {code}: {e}")
        return 0
