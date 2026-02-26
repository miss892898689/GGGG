import urllib.request
import json
import time

BASE_URL = "http://localhost:8004"

def test_get_settings():
    try:
        req = urllib.request.Request(f"{BASE_URL}/api/settings/network")
        with urllib.request.urlopen(req) as response:
            if response.status == 200:
                data = json.loads(response.read().decode())
                print(f"[PASS] GET /api/settings/network: {data}")
                return data
            else:
                print(f"[FAIL] GET returned status {response.status}")
                return None
    except Exception as e:
        print(f"[FAIL] GET request failed: {e}")
        return None

def test_post_settings(data):
    try:
        jsondata = json.dumps(data).encode('utf-8')
        req = urllib.request.Request(
            f"{BASE_URL}/api/settings/network", 
            data=jsondata,
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req) as response:
            if response.status == 200:
                resp_data = json.loads(response.read().decode())
                print(f"[PASS] POST /api/settings/network successful: {resp_data}")
                return True
            else:
                print(f"[FAIL] POST returned status {response.status}")
                return False
    except Exception as e:
        print(f"[FAIL] POST request failed: {e}")
        return False

if __name__ == "__main__":
    print("Testing Network Settings API...")
    
    # 1. Initial GET
    current_settings = test_get_settings()
    
    if current_settings is not None:
        # 2. Update with test data
        new_settings = {
            "ipv4": {
                "ip": "192.168.1.100",
                "mask": "255.255.255.0",
                "gateway": "192.168.1.1",
                "dns": "8.8.8.8"
            },
            "activeTab": "ipv4"
        }
        
        if test_post_settings(new_settings):
            # 3. Verify update
            updated_settings = test_get_settings()
            if updated_settings and updated_settings.get("ipv4", {}).get("ip") == "192.168.1.100":
                print("[PASS] Verification successful: Settings updated correctly.")
            else:
                print("[FAIL] Verification failed: Settings not updated.")
        else:
            print("[FAIL] Skipping verification due to POST failure.")
    else:
        print("[FAIL] Cannot proceed with test due to initial GET failure.")
