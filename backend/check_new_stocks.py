import urllib.request
import json
import time

def check_new_stocks():
    url = "http://localhost:8000/api/market/recommend_new_stocks"
    print(f"Checking {url}")
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req) as response:
            content = response.read().decode('utf-8')
            data = json.loads(content)
            
            for stock in data:
                print(f"Code: {stock['code']}, Name: {stock['name']}")
                print(f"  Issue Price: {stock['issue_price']}")
                print(f"  Latest Price: {stock['latest_price']}")
                print(f"  Change: {stock['change_percent']}%")
                print(f"  Summary: {stock['analysis']['summary']}")
                print("-" * 20)

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_new_stocks()
