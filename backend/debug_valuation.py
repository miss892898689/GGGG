
import urllib.request
import json

def check_server():
    url = "http://localhost:8000/api/funds/holdings"
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req) as response:
            content = response.read().decode('utf-8')
            data = json.loads(content)
            
            for fund in data:
                if fund['code'] == '018125':
                    print(f"Fund: {fund['name']} ({fund['code']})")
                    print(f"Current NAV: {fund['current_nav']}")
                    print(f"Daily Gain: {fund['daily_gain']}")
                    print(f"Estimate Change: {fund['estimate_change']}%")
                    
    except Exception as e:
        print(f"Error checking server: {e}")

check_server()

