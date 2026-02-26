import urllib.request
import json
import time

BASE_URL = "http://localhost:8000"

def add_holding(code, name, quantity, cost):
    url = f"{BASE_URL}/api/holdings"
    data = {
        "stock_code": code,
        "stock_name": name,
        "quantity": quantity,
        "cost_price": cost
    }
    req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req) as response:
            print(f"Added {code}: {response.status}")
            return json.loads(response.read().decode('utf-8'))
    except Exception as e:
        print(f"Failed to add {code}: {e}")
        return None

def get_holdings():
    url = f"{BASE_URL}/api/holdings"
    try:
        with urllib.request.urlopen(url) as response:
            data = json.loads(response.read().decode('utf-8'))
            print(f"Current holdings count: {len(data)}")
            return data
    except Exception as e:
        print(f"Failed to get holdings: {e}")
        return []

# Test
print("Initial holdings:")
get_holdings()

print("\nAdding first holding...")
add_holding("600519", "Moutai", 100, 1800)

print("\nVerifying first holding...")
h1 = get_holdings()

print("\nAdding second holding...")
add_holding("000858", "Wuliangye", 200, 150)

print("\nVerifying both holdings...")
h2 = get_holdings()

if len(h2) > len(h1):
    print("\nSUCCESS: Holdings increased.")
else:
    print("\nFAILURE: Holdings did not increase. Logic error suspected.")
