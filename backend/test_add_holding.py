
import urllib.request
import json

url = "http://localhost:8000/api/holdings"
data = {
    "stock_code": "600519",
    "stock_name": "贵州茅台",
    "quantity": 100,
    "cost_price": 1800.0,
    "target_profit_price": 2000.0,
    "stop_loss_price": 1700.0
}

req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers={'Content-Type': 'application/json'})

try:
    with urllib.request.urlopen(req) as response:
        print(f"Status: {response.status}")
        print(f"Response: {response.read().decode('utf-8')}")
except Exception as e:
    print(f"Error: {e}")
