
import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from server import fetch_fund_holdings, fetch_sina_data, fetch_fund_realtime_valuation, fetch_fund_official_nav
from datetime import datetime, timedelta

def verify_valuation(fund_code):
    print(f"Verifying valuation for {fund_code}...")
    
    # 1. Fetch Holdings (should now include HK stocks)
    holdings = fetch_fund_holdings(fund_code)
    print(f"Found {len(holdings)} holdings.")
    for h in holdings:
        print(f"  {h['code']}: {h['weight']}%")
        
    # 2. Fetch Prices
    codes = [h['code'] for h in holdings]
    market_data = fetch_sina_data(codes)
    price_map = {item['code']: item for item in market_data}
    
    print(f"Fetched prices for {len(market_data)} stocks.")
    
    # 3. Calculate Smart Estimate
    smart_fluctuation = 0
    total_weight = 0
    
    for h in holdings:
        code = h['code']
        weight = h['weight']
        if code in price_map:
            change = price_map[code]['change_percent']
            print(f"  {code}: {change}% (Weight: {weight})")
            smart_fluctuation += change * (weight / 100)
            total_weight += weight
            
    print(f"Raw Sum: {smart_fluctuation:.4f}")
    print(f"Total Weight: {total_weight:.2f}")
    
    if total_weight > 0:
        normalized_fluctuation = (smart_fluctuation * 100) / total_weight
        print(f"Normalized Smart Estimate: {normalized_fluctuation:.4f}%")
    else:
        normalized_fluctuation = 0
        print("Normalized Smart Estimate: 0%")
        
    # 4. Fetch TianTian Data
    tt_data = fetch_fund_realtime_valuation(fund_code)
    
    # 5. Check Official NAV (The Fix)
    official_data = None
    try:
        import urllib.request
        import re
        url = f"http://fund.eastmoney.com/f10/F10DataApi.aspx?type=lsjz&code={fund_code}&page=1&per=1"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=3) as response:
            content = response.read().decode('utf-8')
            
        date_match = re.search(r'<td>(\d{4}-\d{2}-\d{2})</td>', content)
        if date_match:
            date_str = date_match.group(1)
            row_pattern = r'<tr><td>' + date_str + r'</td>(.*?)</tr>'
            row_match = re.search(row_pattern, content)
            
            if row_match:
                row_content = row_match.group(1)
                pcts = re.findall(r'>([-\d\.]+)%', row_content)
                if pcts:
                    official_data = {"date": date_str, "rate": float(pcts[0])}
    except Exception as e:
        print(f"Error fetching official NAV: {e}")
    
    print("\n--- Decision Logic ---")
    final_result = 0
    
    if official_data:
        print(f"Official NAV found: {official_data['date']} -> {official_data['rate']}%")
        
        # Determine target date (similar to server.py)
        now = datetime.now()
        target_date_str = (now - timedelta(days=1)).strftime("%Y-%m-%d") if now.hour < 9 else now.strftime("%Y-%m-%d")
        print(f"Target Date: {target_date_str}")
        
        if official_data['date'] >= target_date_str:
            print(f"✅ Official NAV is up-to-date! Using Official Rate: {official_data['rate']}%")
            final_result = official_data['rate']
        else:
            print("⚠️ Official NAV is old.")
            if tt_data:
                print(f"Fallback to TianTian: {tt_data['gszzl']}%")
                blend = (normalized_fluctuation + tt_data['gszzl']) / 2
                print(f"Blended Result: {blend:.4f}%")
                final_result = blend
    else:
        print("❌ No Official NAV found.")
        if tt_data:
             blend = (normalized_fluctuation + tt_data['gszzl']) / 2
             print(f"Blended Result: {blend:.4f}%")
             final_result = blend
             
    print(f"\n🚀 FINAL VALUATION USED: {final_result}%")


if __name__ == "__main__":
    verify_valuation("016874")
