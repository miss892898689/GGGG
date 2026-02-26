
import urllib.request
import json

def fetch_sina_batch(codes):
    # Prefix handling
    query_list = []
    for code in codes:
        if len(code) == 5:
            query_list.append(f"hk{code}")
        elif code.startswith(('6', '5', '9')):
            query_list.append(f"sh{code}")
        elif code.startswith(('0', '1', '2', '3')):
            query_list.append(f"sz{code}")
        elif code.startswith(('4', '8')):
            query_list.append(f"bj{code}")
            
    url = f"http://hq.sinajs.cn/list={','.join(query_list)}"
    print(f"Fetching {url}")
    
    headers = {'Referer': 'https://finance.sina.com.cn'}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as response:
        content = response.read().decode('gbk')
        
    for line in content.split('\n'):
        if not line: continue
        parts = line.split('=')
        if len(parts) < 2: continue
        
        key = parts[0].split('_')[-1]
        data = parts[1].strip('";').split(',')
        if len(data) > 3:
            name = data[0]
            if "hk" in key:
                 # HK: English Name, Chinese Name, Open, PrevClose, High, Low, Last, Change, Change%
                 # indices: 0=Eng, 1=Chi, 2=Open, 3=PrevClose, 6=Last, 8=Change%
                 name = data[1]
                 price = float(data[6])
                 change_pct = float(data[8])
            else:
                 # A-share: Name, Open, PrevClose, Price...
                 price = float(data[3])
                 prev_close = float(data[2])
                 if prev_close > 0:
                    change_pct = (price - prev_close) / prev_close * 100
                 else:
                    change_pct = 0
            
            print(f"{key} ({name}): {change_pct:.2f}%")

if __name__ == "__main__":
    hk_stocks = ["00981", "01347", "09988", "00700", "01686"]
    a_stocks = ["688525", "301308", "688766", "688031"]
    fetch_sina_batch(hk_stocks + a_stocks)
