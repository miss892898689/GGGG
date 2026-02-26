
import urllib.request
import json
import re

def fetch_fund_realtime_valuation(fund_code):
    url = f"http://fundgz.1234567.com.cn/js/{fund_code}.js"
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            text = response.read().decode('utf-8')
            # Format: jsonpgz({"fundcode":"...","name":"...","jzrq":"...","dwjz":"...","gsz":"...","gszzl":"...","gztime":"..."});
            match = re.search(r'jsonpgz\((.*?)\);', text)
            if match:
                json_str = match.group(1)
                data = json.loads(json_str)
                return data
    except Exception as e:
        print(f"Error fetching fund valuation: {e}")
    return None

def main():
    code = "016874"
    print(f"Fetching data for {code}...")
    
    valuation = fetch_fund_realtime_valuation(code)
    print("TianTian Valuation:", valuation)
    
    if valuation:
        gszzl = valuation.get('gszzl', '0')
        print(f"TianTian Estimate Change: {gszzl}%")
        print(f"Time: {valuation.get('gztime', '')}")

if __name__ == "__main__":
    main()
