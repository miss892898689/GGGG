import urllib.request
import json
import time

def check_server_fund(fund_code):
    url = f"http://localhost:8000/api/funds/holdings"
    print(f"Checking {url} for {fund_code}")
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req) as response:
            content = response.read().decode('utf-8')
            data = json.loads(content)
            
            for fund in data:
                if fund['code'] == fund_code:
                    print(f"--- Fund {fund_code} ---")
                    print(f"Name: {fund['name']}")
                    print(f"Daily Gain: {fund.get('daily_gain')}")
                    print(f"Estimate Change: {fund.get('estimate_change')}")
                    
                    # Also check if holdings are returned correctly (implicit check)
                    # If daily_gain matches ETF gain (approx +3.5%), it works.
                    return
            print(f"Fund {fund_code} not found in response")
            
    except Exception as e:
        print(f"Error: {e}")

# Wait a bit for server to start and cache
time.sleep(2)
check_server_fund("008701")
