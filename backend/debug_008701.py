import urllib.request
import re
import json

def fetch_fund_realtime_valuation(fund_code):
    """Fetch real-time estimated valuation from TianTian Fund"""
    try:
        # TianTian Fund API: jsonpgz({...})
        url = f"http://fundgz.1234567.com.cn/js/{fund_code}.js"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=2) as response:
            content = response.read().decode('utf-8')
            
        # Parse JSONP: jsonpgz({...});
        if content.startswith("jsonpgz(") and content.endswith(");"):
            json_str = content[8:-2]
            data = json.loads(json_str)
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
                
            # Filter valid stock/ETF codes
            # Added '5' (SH ETF), '1' (SZ ETF/Fund)
            if code.startswith(('6', '0', '3', '4', '8', '5', '1')):
                holdings_data.append({"code": code, "weight": weight})
        
        # Take top 10 just in case
        result = holdings_data[:10]
        return result
    except Exception as e:
        print(f"Error fetching holdings for {fund_code}: {e}")
        return []

def fetch_etf_holdings(fund_code):
    """Try to fetch ETF holdings specifically"""
    try:
        # ETF Holdings are often in different table or type
        # For ETF Feeder, look for jjcc (Funds Held)
        # FundArchivesDatas.aspx?type=jjcc&code=008701
        
        url = f"http://fundf10.eastmoney.com/FundArchivesDatas.aspx?type=jjcc&code={fund_code}&topline=10"
        print(f"Fetching ETF Holdings for {fund_code} from {url}")
        
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=3) as response:
            content = response.read().decode('utf-8')
            
        # Try to find funds held: usually >FundCode</a> ...
        # Or look for "基金投资明细"
        # Since I am not sure about the HTML structure for ETF holdings, I will print part of it.
        # But wait, the standard holdings logic might filter out '518880' if it doesn't start with 6/0/3/4/8?
        # 518880 starts with 5. My previous logic filtered it out!
        # Let's see if 518880 is there.
        
        matches = re.findall(r'>(\d{6})</a>.*?<td[^>]*>([\d\.]+)%</td>', content, re.DOTALL)
        print(f"Raw Matches: {matches}")
        
        return matches
    except Exception as e:
        print(f"Error: {e}")
        return []

print(f"--- Diagnosing 008701 ---")
val = fetch_fund_realtime_valuation("008701")
print(f"TianTian Valuation: {val}")

holdings = fetch_fund_holdings("008701")
print(f"Standard Holdings (filtered): {holdings}")

etf_holdings = fetch_etf_holdings("008701")
print(f"Raw ETF Holdings: {etf_holdings}")
