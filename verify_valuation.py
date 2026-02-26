import urllib.request
import json
import re
import time

def get_stock_prefix(code):
    # HK: 5 digits (e.g. 00700, 03690)
    if len(code) == 5 and code.isdigit():
        return f"hk{code}"
        
    # SH: 6xxxx (Main/STAR), 5xxxx (ETF), 9xxxx (B-share)
    if code.startswith(('6', '5', '9')):
        return f"sh{code}"
    # SZ: 0xxxx (Main), 3xxxx (ChiNext), 1xxxx (ETF), 2xxxx (B-share)
    elif code.startswith(('0', '1', '2', '3')):
        return f"sz{code}"
    # BJ: 4xxxx, 8xxxx
    elif code.startswith(('4', '8')):
        return f"bj{code}"
    
    # Default fallback
    return f"sh{code}"

def fetch_fund_holdings(fund_code):
    print(f"Fetching Holdings for {fund_code}...")
    url = f"http://fundf10.eastmoney.com/FundArchivesDatas.aspx?type=jjcc&code={fund_code}&topline=10"
    
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=5) as response:
            content = response.read().decode('utf-8')
            
        matches = re.findall(r'>(\d{5,6})</a>.*?<td[^>]*>([\d\.]+)%</td>', content, re.DOTALL)
        
        holdings_data = []
        seen_codes = set()
        
        for m in matches:
            code = m[0]
            if code in seen_codes: continue
            
            try:
                weight = float(m[1])
            except:
                weight = 0
                
            if len(code) == 5 or code.startswith(('6', '0', '3', '4', '8', '5', '1')):
                holdings_data.append({"code": code, "weight": weight})
                seen_codes.add(code)
            
            if len(holdings_data) >= 20: break
        
        holdings_data.sort(key=lambda x: x['weight'], reverse=True)
        return holdings_data[:10]
    except Exception as e:
        print(f"Error: {e}")
        return []

def fetch_sina_data(stock_codes):
    if not stock_codes: return []
    
    prefixes = [get_stock_prefix(code) for code in stock_codes]
    print(f"Querying Sina with: {prefixes}")
    query_list = ",".join(prefixes)
    url = f"http://hq.sinajs.cn/list={query_list}"
    
    try:
        headers = {'Referer': 'https://finance.sina.com.cn'}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as response:
            content = response.read().decode('gbk')
            
        results = []
        lines = content.strip().split('\n')
        code_map = {get_stock_prefix(c): c for c in stock_codes}
        
        for line in lines:
            if not line or '="' not in line: continue
            
            parts = line.split('=')
            key = parts[0].split('_')[-1]
            original_code = code_map.get(key, key[2:])
            data_str = parts[1].strip('";')
            
            if not data_str:
                print(f"Empty data for {key}")
                continue
                
            data = data_str.split(',')
            print(f"Data for {key} ({original_code}): {data[:3]}...")
            
            is_hk = key.startswith('hk')
            
            price = 0
            change_percent = 0
            
            if is_hk and len(data) >= 18:
                current_price = float(data[6])
                prev_close = float(data[3])
                if current_price == 0: current_price = prev_close
                change = current_price - prev_close
                change_percent = (change / prev_close * 100) if prev_close > 0 else 0
                price = current_price
            elif not is_hk and len(data) >= 30:
                current_price = float(data[3])
                prev_close = float(data[2])
                if current_price == 0: current_price = prev_close
                change = current_price - prev_close
                change_percent = (change / prev_close * 100) if prev_close > 0 else 0
                price = current_price
            else:
                print(f"Invalid data length for {key}: {len(data)}")
                continue

            results.append({
                "code": original_code,
                "price": price,
                "change_percent": change_percent
            })
            
        return results
    except Exception as e:
        print(f"Error Sina: {e}")
        return []

def simulate_valuation(fund_code):
    holdings = fetch_fund_holdings(fund_code)
    print(f"Holdings: {holdings}")
    
    if not holdings:
        print("No holdings found.")
        return

    codes = [h['code'] for h in holdings]
    prices = fetch_sina_data(codes)
    price_map = {p['code']: p for p in prices}
    
    smart_fluctuation = 0
    total_weight = 0
    
    for h in holdings:
        code = h['code']
        weight = h['weight']
        if code in price_map:
            change = price_map[code]['change_percent']
            print(f"  {code}: Weight {weight}%, Change {change}%")
            smart_fluctuation += change * (weight / 100)
            total_weight += weight
        else:
            print(f"  {code}: Price not found")
            
    if total_weight > 0:
        smart_fluctuation = (smart_fluctuation * 100) / total_weight
        
    print(f"Total Weight: {total_weight}%")
    print(f"Smart Estimate: {smart_fluctuation:.2f}%")

if __name__ == "__main__":
    simulate_valuation("016874")
