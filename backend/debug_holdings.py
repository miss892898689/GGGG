
import urllib.request
import re

def fetch_fund_holdings(fund_code):
    url = f"http://fundf10.eastmoney.com/FundArchivesDatas.aspx?type=jjcc&code={fund_code}&topline=10"
    print(f"Fetching Holdings for {fund_code} from {url}")
    
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=3) as response:
        content = response.read().decode('utf-8')
        
    print(f"Content length: {len(content)}")
    
    # Find all dates
    dates = re.findall(r'(\d{4}-\d{2}-\d{2})', content)
    print(f"Dates found: {dates}")
    
    # Check for table structure
    # Print the first 2000 chars to see headers
    print("First 2000 chars:")
    print(content[:2000])

if __name__ == "__main__":
    fetch_fund_holdings("016874")
