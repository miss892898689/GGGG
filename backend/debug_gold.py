import urllib.request
import json

def fetch_sina_data(stock_codes):
    if not stock_codes:
        return {}
    
    # Simple prefix logic
    prefixed_codes = []
    for code in stock_codes:
        if code.startswith('6') or code.startswith('5'): # 5 for ETF (sh)
            prefixed_codes.append(f"sh{code}")
        elif code.startswith(('0', '3', '1')): # 1 for ETF (sz) - wait, 159xxx is sz
             # 51xxxx is sh
             # 159xxx is sz
             if code.startswith('5'):
                 prefixed_codes.append(f"sh{code}")
             else:
                 prefixed_codes.append(f"sz{code}")
        else:
            prefixed_codes.append(f"sh{code}")
            
    query = ",".join(prefixed_codes)
    url = f"http://hq.sinajs.cn/list={query}"
    print(f"Fetching: {url}")
    
    try:
        headers = {'Referer': 'https://finance.sina.com.cn'}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as response:
            content = response.read().decode('gbk')
            
        data_map = {}
        lines = content.strip().split('\n')
        for line in lines:
            if not line: continue
            parts = line.split('=')
            if len(parts) < 2: continue
            
            key = parts[0].split('_')[-1] 
            code = key[2:]
            
            val_str = parts[1].strip('";')
            vals = val_str.split(',')
            if len(vals) < 10: continue
            
            name = vals[0]
            current = float(vals[3])
            prev = float(vals[2])
            change_pct = (current - prev) / prev * 100 if prev else 0
            
            print(f"{name} ({code}): Current={current}, Prev={prev}, Change={change_pct:.2f}%")
            
            data_map[code] = {
                "name": name,
                "current": current,
                "change_pct": change_pct
            }
        return data_map
    except Exception as e:
        print(f"Error: {e}")
        return {}

# Check 518880 (HuaXia Gold ETF)
fetch_sina_data(['518880'])
