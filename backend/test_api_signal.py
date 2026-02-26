
import urllib.request
import json
import urllib.parse

try:
    # Use a common stock code
    stock_code = "600519"
    url = f"http://localhost:8000/api/market/realtime?stock_codes={stock_code}"
    print(f"Fetching from {url}...")
    
    with urllib.request.urlopen(url) as response:
        if response.status == 200:
            data_bytes = response.read()
            data_str = data_bytes.decode('utf-8')
            data = json.loads(data_str)
            
            print("API Response for 600519:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            
            # Check for new fields
            if data and len(data) > 0:
                stock = data[0]
                has_signal = 'signal' in stock
                has_confidence = 'confidence' in stock
                has_reason = 'reason' in stock
                
                if has_signal and has_confidence and has_reason:
                    print(f"\nSUCCESS: Signal fields found! Signal: {stock.get('signal')}, Conf: {stock.get('confidence')}")
                else:
                    print(f"\nFAILURE: Signal fields missing! Signal: {has_signal}, Conf: {has_confidence}, Reason: {has_reason}")
            else:
                print("\nFAILURE: No data returned")
        else:
            print(f"Error: {response.status} - {response.reason}")

except Exception as e:
    print(f"Exception: {e}")
