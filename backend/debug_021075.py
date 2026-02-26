import urllib.request
import re
import json

def fetch_fund_realtime_valuation(fund_code):
    """Fetch real-time estimated valuation from TianTian Fund"""
    try:
        # TianTian Fund API: jsonpgz({...})
        url = f"http://fundgz.1234567.com.cn/js/{fund_code}.js"
        print(f"Fetching from {url}")
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=2) as response:
            content = response.read().decode('utf-8')
            
        print(f"Content: {content}")
        # Parse JSONP: jsonpgz({...});
        if content.startswith("jsonpgz(") and content.endswith(");"):
            json_str = content[8:-2]
            data = json.loads(json_str)
            print(f"Parsed Data: {data}")
            return data
        return None
    except Exception as e:
        print(f"Error fetching fund valuation for {fund_code}: {e}")
        return None

def fetch_fund_holdings(fund_code):
    """Fetch fund top 10 holdings and their weights from EastMoney"""
    try:
        # Use EastMoney Fund Archives (Jijin Chicang) page which contains the holdings table
        url = f"http://fundf10.eastmoney.com/FundArchivesDatas.aspx?type=jjcc&code={fund_code}&topline=10"
        print(f"Fetching Holdings for {fund_code} from {url}")
        
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=3) as response:
            content = response.read().decode('utf-8')
            
        # Matches: >Code</a> ... >Weight%</td>
        matches = re.findall(r'>(\d{6})</a>.*?<td[^>]*>([\d\.]+)%</td>', content, re.DOTALL)
        
        holdings_data = []
        for m in matches:
            code = m[0]
            try:
                weight = float(m[1])
            except:
                weight = 0
                
            # Filter valid stock codes
            # Added '5' (SH ETF), '1' (SZ ETF/Fund)
            if code.startswith(('6', '0', '3', '4', '8', '5', '1')):
                holdings_data.append({"code": code, "weight": weight})
        
        return holdings_data[:10]
    except Exception as e:
        print(f"Error fetching holdings for {fund_code}: {e}")
        return []

print(f"--- Diagnosing 021075 ---")
val = fetch_fund_realtime_valuation("021075")
print(f"TianTian Valuation: {val}")

holdings = fetch_fund_holdings("021075")
print(f"Holdings: {holdings}")
