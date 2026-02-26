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
            
            found = False
            for fund in data:
                if fund['code'] == fund_code:
                    print(f"--- Fund {fund_code} ---")
                    print(f"Name: {fund['name']}")
                    print(f"Cost: {fund['cost']}")
                    print(f"Current NAV: {fund['current_nav']}")
                    print(f"Daily Gain: {fund.get('daily_gain')}")
                    print(f"Estimate Change: {fund.get('estimate_change')}")
                    print(f"Market Value: {fund.get('market_value')}")
                    print(f"Yield: {fund.get('holding_yield')}%")
                    found = True
            
            if not found:
                print(f"Fund {fund_code} not found in response")
            
    except Exception as e:
        print(f"Error: {e}")

# Wait a bit for server to start and cache
time.sleep(2)
check_server_fund("021075")
