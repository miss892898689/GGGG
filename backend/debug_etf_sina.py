import urllib.request
import json

def fetch_sina_data(stock_codes):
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
        print(f"Requesting {full_code}")
            
    query = ",".join(prefixed_codes)
    url = f"http://hq.sinajs.cn/list={query}"
    
    try:
        headers = {'Referer': 'https://finance.sina.com.cn'}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as response:
            content = response.read().decode('gbk')
            print(f"Content: {content}")
            
            data_map = {}
            lines = content.strip().split('\n')
            for line in lines:
                if '="' in line:
                    parts = line.split('="')
                    key = parts[0].split('hq_str_')[1] # sh600519
                    code = key[2:] # 600519
                    
                    val_str = parts[1].strip('";')
                    if val_str:
                        vals = val_str.split(',')
                        if len(vals) > 3:
                            name = vals[0]
                            open_price = float(vals[1])
                            prev_close = float(vals[2])
                            current_price = float(vals[3])
                            
                            # Calculate change
                            if current_price == 0 and prev_close > 0:
                                # Market might be closed or pre-open, use prev_close
                                # Or if it's really 0?
                                print(f"Warning: Price 0 for {code}")
                                current_price = prev_close 
                                
                            change_percent = 0
                            if prev_close > 0:
                                change_percent = (current_price - prev_close) / prev_close * 100
                                
                            print(f"{code}: {name} Price={current_price} Prev={prev_close} Change={change_percent:.2f}%")
    except Exception as e:
        print(f"Error: {e}")

fetch_sina_data(['516120', '159562'])
