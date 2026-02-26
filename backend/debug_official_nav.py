import urllib.request
import re

def fetch_fund_official_nav(fund_code):
    """Fetch official historical NAV from EastMoney to get the exact daily gain"""
    try:
        # F10DataApi returns HTML table with historical NAVs
        url = f"http://fund.eastmoney.com/f10/F10DataApi.aspx?type=lsjz&code={fund_code}&page=1&per=1"
        print(f"Fetching: {url}")
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=5) as response:
            content = response.read().decode('utf-8')
            
        print(f"Content length: {len(content)}")
        print(f"First 500 chars: {content[:500]}")
        
        # Simpler regex: Find the date, then find the percentage a few tags later
        date_match = re.search(r'<td>(\d{4}-\d{2}-\d{2})</td>', content)
        if date_match:
            date_str = date_match.group(1)
            print(f"Found Date: {date_str}")
            
            # Find percentage (it usually has a % sign)
            # Be careful not to match other percentages
            # Structure: <tr><td>Date</td><td>NAV</td><td>CumNAV</td><td...>Rate%</td>
            
            # Let's extract the first row <tr>...</tr>
            row_match = re.search(r'<tr>(.*?)</tr>', content)
            if row_match:
                row_content = row_match.group(1)
                print(f"Row Content: {row_content}")
                
                # Robust approach: Find all numbers with % in the row
                pcts = re.findall(r'>([-\d\.]+)%', row_content)
                if pcts:
                    rate = float(pcts[0])
                    print(f"Found Rate: {rate}%")
                    return {"date": date_str, "rate": rate}
                else:
                    print("No percentage found in row.")
            else:
                print("No row found.")
        else:
            print("No date found.")
                        
        return None
    except Exception as e:
        print(f"Error fetching official NAV for {fund_code}: {e}")
        return None

if __name__ == "__main__":
    fetch_fund_official_nav("016874")
