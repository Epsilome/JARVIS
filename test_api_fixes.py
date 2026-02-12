
import requests
import sys
import time
import json

BASE_URL = "http://localhost:8000"

def test_api():
    print("Waiting for API server to start...")
    time.sleep(5) # Give it 5s to start

    # 1. Test System Status
    try:
        r = requests.get(f"{BASE_URL}/api/system", timeout=5)
        print(f"System Status: {r.status_code}")
        if r.status_code == 200:
            print("System OK")
    except Exception as e:
        print(f"Failed to connect to API: {e}")
        return

    # 2. Test Weather (was 401)
    try:
        r = requests.get(f"{BASE_URL}/api/weather", timeout=10)
        print(f"Weather Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(f"Weather: {data.get('temp')}C, {data.get('description')}")
        else:
            print(f"Weather Error: {r.text}")
    except Exception as e:
        print(f"Weather Exception: {e}")

    # 3. Test Prayer (was 302/500)
    try:
        r = requests.get(f"{BASE_URL}/api/prayer", timeout=10)
        print(f"Prayer Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(f"Prayer Response: {data.get('response')[:50]}...")
        else:
            print(f"Prayer Error: {r.text}")
    except Exception as e:
        print(f"Prayer Exception: {e}")

    # 4. Test Movies (was empty?)
    try:
        r = requests.get(f"{BASE_URL}/api/movies", timeout=10)
        print(f"Movies Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json() # Expecting list or {results: []}
            if isinstance(data, list):
                print(f"Movies Count (List): {len(data)}")
            else:
                 # Check 'results' key
                 results = data.get('results', [])
                 print(f"Movies Count (Dict): {len(results)}")
        else:
            print(f"Movies Error: {r.text}")
    except Exception as e:
        print(f"Movies Exception: {e}")

test_api()
