import urllib.request
import re

def check_pingzong(code):
    url = f"http://fund.eastmoney.com/PINGZONGDATA/{code}.js"
    print(f"Fetching {url}")
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req) as response:
            content = response.read().decode('utf-8')
            print(f"Content snippet: {content[:500]}")
            
            # Look for fund codes or ETF codes
            # Usually in "stockCodes" or similar
            # Or "fundCodes"
            
            stock_codes = re.findall(r'stockCodes\s*:\s*\[(.*?)\]', content)
            print(f"Stock Codes: {stock_codes}")
            
            # Check for ETF codes (5xxxxx)
            etf_codes = re.findall(r'"(5\d{5})"', content)
            print(f"Possible ETF Codes (5xxxxx): {etf_codes}")

    except Exception as e:
        print(f"Error: {e}")

check_pingzong("008701")
