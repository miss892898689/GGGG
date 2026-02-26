
import urllib.request
import urllib.parse
import json
import time

BASE_URL = "http://localhost:8000"

def get_holdings():
    url = f"{BASE_URL}/api/holdings"
    with urllib.request.urlopen(url) as response:
        return json.loads(response.read().decode('utf-8'))

def get_realtime_data(codes):
    # Axios default array serialization: key[]=value&key[]=value
    # But standard urllib.parse.urlencode with doseq=True produces key=value&key=value
    # Let's see what server expects. Server checks for 'stock_codes' and 'stock_codes[]'
    
    # Construct query string manually to mimic likely Axios behavior or just standard standard
    params = []
    for code in codes:
        params.append(('stock_codes[]', code))
    
    query_string = urllib.parse.urlencode(params)
    url = f"{BASE_URL}/api/market/realtime?{query_string}"
    print(f"Requesting: {url}")
    
    try:
        with urllib.request.urlopen(url) as response:
            return json.loads(response.read().decode('utf-8'))
    except Exception as e:
        print(f"Error fetching realtime data: {e}")
        return []

def main():
    print("--- Simulating MarketPage Logic ---")
    
    # 1. Fetch Holdings
    holdings = get_holdings()
    holding_codes = [h['stock_code'] for h in holdings]
    print(f"Holdings Codes: {holding_codes}")
    
    # 2. Manual Codes (simulated)
    manual_codes = ['600000', '000001']
    
    # 3. Combine
    all_codes = list(set(manual_codes + holding_codes))
    print(f"All Codes: {all_codes}")
    
    if not all_codes:
        print("No codes to fetch.")
        return

    # 4. Fetch Market Data
    market_data = get_realtime_data(all_codes)
    print(f"Market Data Count: {len(market_data)}")
    for item in market_data:
        print(f" - {item['code']} ({item['name']}): {item['price']}")

if __name__ == "__main__":
    main()
