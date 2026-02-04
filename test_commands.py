import requests
import json
import time

API_URL = "http://127.0.0.1:8000/api/chat"

def test_command(command, description):
    print(f"\n--- Testing: {description} ('{command}') ---")
    payload = {"message": command, "speak_response": False}
    try:
        start_time = time.time()
        response = requests.post(API_URL, json=payload)
        duration = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            print(f"Response (Time: {duration:.2f}s):")
            print(f"Success: {data.get('success')}")
            print(f"Message: {data.get('response')}")
        else:
            print(f"Error {response.status_code}: {response.text}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    # Test 1: Search (should use search_web)
    test_command("search for dragonball", "Search Query")
    
    # Test 2: Open Tab (should use control_browser or be redirected)
    test_command("open new tab google.com", "Open Tab")
    
    # Test 3: Close Tab (should use close_mulitple_tabs or control_browser)
    test_command("close tab", "Close Tab")

    # Test 4: Edge Case - Multiple tab close
    test_command("close the first and second tabs", "Multiple Tab Close")

    # Test 5: Ambiguous Open (should intercept to search_web if regex works)
    test_command("open new tab dragonball", "Ambiguous Open (Search?)")

    # Test 6: Specific Tab Close (should use control_browser or close_multiple_tabs)
    test_command("close tab 2", "Close Specific Tab")
    
    # Test 7: Weird casing
    test_command("SEARCH FOR ONE PIECE", "Uppercase Search")
    
    # Test 8: Speech Test (Qwen Check)
    # Note: Requires manual server restart if code changed
    print("\n--- Testing: Speech Response (TTS Check) ---")
    payload = {"message": "What is 10 plus 10?", "speak_response": True}
    try:
        r = requests.post(API_URL, json=payload)
        print(f"Response: {r.json().get('response')}")
    except Exception as e:
        print(f"Speech test failed: {e}")
