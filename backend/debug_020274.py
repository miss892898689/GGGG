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
            return {
                "gsz": float(data['gsz']),      # Real-time estimate
                "gszzl": float(data['gszzl']),  # Estimate growth rate %
                "dwjz": float(data['dwjz']),    # Last official NAV
                "gztime": data['gztime']        # Estimate time
            }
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
        
        # Take top 10 just in case
        result = holdings_data[:10]
        return result
    except Exception as e:
        print(f"Error fetching holdings for {fund_code}: {e}")
        return []

def fetch_sina_data(stock_codes):
    """Debug fetch_sina_data"""
    if not stock_codes:
        return {}
    
    # Simple prefix logic
    prefixed_codes = []
    for code in stock_codes:
        if code.startswith(('600', '601', '603', '688')):
             prefix = "sh"
        elif code.startswith(('000', '002', '300')):
             prefix = "sz"
        elif code.startswith(('4', '8')):
             prefix = "bj"
        elif code.startswith('5'): # Shanghai ETF
             prefix = "sh"
        elif code.startswith('1'): # Shenzhen ETF/LOF (159, 16)
             prefix = "sz"
        else:
             prefix = "sh" # Default fallback
        
        full_code = f"{prefix}{code}"
        prefixed_codes.append(full_code)
        print(f"Trying prefix logic for {code} -> {full_code}")
            
    query = ",".join(prefixed_codes)
    url = f"http://hq.sinajs.cn/list={query}"
    print(f"Fetching Sina: {url}")
    
    try:
        headers = {'Referer': 'https://finance.sina.com.cn'}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as response:
            content = response.read().decode('gbk')
            print(f"Sina Content: {content}")
            
    except Exception as e:
        print(f"Error Sina: {e}")

print(f"--- Diagnosing 020274 ---")
val = fetch_fund_realtime_valuation("020274")
print(f"TianTian Valuation: {val}")

holdings = fetch_fund_holdings("020274")
print(f"Holdings: {holdings}")

fetch_sina_data(["020274"])
