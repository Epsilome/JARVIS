
import httpx
import time

def test_hardware_search():
    print("Testing Hardware Search API...")
    try:
        r = httpx.get("http://localhost:8000/api/hardware/search?query=ryzen 9", timeout=10)
        r.raise_for_status()
        data = r.json()
        print(f"Status: {r.status_code}")
        print(f"Results Count: {data['count']}")
        if data['results']:
            print("First Result:", data['results'][0])
        else:
            print("No results found.")
            
        r = httpx.get("http://localhost:8000/api/hardware/search?query=rtx 4090", timeout=10)
        data = r.json()
        print(f"RTX 4090 Results: {data['count']}")
        if data['results']:
            print("First GPU:", data['results'][0])
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_hardware_search()
