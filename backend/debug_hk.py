
import urllib.request

def fetch_hk_stock(code):
    url = f"http://hq.sinajs.cn/list=hk{code}"
    print(f"Fetching {url}...")
    try:
        req = urllib.request.Request(url, headers={'Referer': 'https://finance.sina.com.cn'})
        with urllib.request.urlopen(req) as response:
            content = response.read().decode('gbk')
            print(content)
            
            # Parse
            if '="' in content:
                data_str = content.split('="')[1].strip('";')
                parts = data_str.split(',')
                print(f"Fields count: {len(parts)}")
                for i, p in enumerate(parts):
                    print(f"{i}: {p}")
    except Exception as e:
        print(e)

if __name__ == "__main__":
    fetch_hk_stock("00700") # Tencent
