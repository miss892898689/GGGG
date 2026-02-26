
import urllib.request
import json

# Assuming ID 6 exists (created by test_add_holding.py)
url = "http://localhost:8000/api/holdings/6"
data = {
    "quantity": 150,
    "cost_price": 1850.0
}

req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), method='PUT')
req.add_header('Content-Type', 'application/json')

try:
    with urllib.request.urlopen(req) as response:
        print(f"Status: {response.status}")
        print(f"Response: {response.read().decode('utf-8')}")
except Exception as e:
    print(f"Error: {e}")
