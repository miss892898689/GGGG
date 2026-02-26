import urllib.request
import urllib.parse
import json
import sys

BASE_URL = "http://localhost:8000"

def make_request(method, url, data=None):
    try:
        req = urllib.request.Request(url, method=method)
        req.add_header('Content-Type', 'application/json')
        if data:
            json_data = json.dumps(data).encode('utf-8')
            req.data = json_data
        
        with urllib.request.urlopen(req) as response:
            return response.status, json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8')
    except Exception as e:
        return 500, str(e)

def test_watchlist():
    print("Testing Watchlist API...")
    
    # 1. Get initial watchlist
    status, result = make_request("GET", f"{BASE_URL}/api/market/watchlist")
    if status == 200:
        print("GET /api/market/watchlist: Success")
        print("Current Watchlist:", result)
    else:
        print(f"GET /api/market/watchlist: Failed ({status}) - {result}")

    # 2. Add a stock
    test_code = "600519" # Moutai
    status, result = make_request("POST", f"{BASE_URL}/api/market/watchlist", {"code": test_code})
    if status == 200:
        print(f"POST /api/market/watchlist ({test_code}): Success")
        print("Updated Watchlist:", result)
    else:
        print(f"POST /api/market/watchlist: Failed ({status}) - {result}")

    # 3. Add duplicate stock
    status, result = make_request("POST", f"{BASE_URL}/api/market/watchlist", {"code": test_code})
    if status == 200:
        print(f"POST /api/market/watchlist (Duplicate): Success (Should be idempotent)")
        print("Updated Watchlist:", result)
    else:
        print(f"POST /api/market/watchlist (Duplicate): Failed ({status})")

    # 4. Abnormal Input (Missing Code)
    status, result = make_request("POST", f"{BASE_URL}/api/market/watchlist", {})
    if status == 400:
        print(f"POST /api/market/watchlist (Missing Code): Success (Caught 400)")
    else:
        print(f"POST /api/market/watchlist (Missing Code): Failed ({status})")

    # 5. Delete the stock
    status, result = make_request("DELETE", f"{BASE_URL}/api/market/watchlist/{test_code}")
    if status == 200:
        print(f"DELETE /api/market/watchlist/{test_code}: Success")
        print("Updated Watchlist:", result)
    else:
        print(f"DELETE /api/market/watchlist/{test_code}: Failed ({status})")

if __name__ == "__main__":
    test_watchlist()
