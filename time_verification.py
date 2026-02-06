import urllib.request
import urllib.error
import urllib.parse
import json
import time

BASE_URL = "http://localhost:8000"

def make_request(url, method="GET", data=None):
    if data:
        data = json.dumps(data).encode("utf-8")
    
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    
    try:
        with urllib.request.urlopen(req) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)
    except Exception as e:
        print(f"Request failed: {e}")
        return None, None

def wait_for_server():
    print("Waiting for server...")
    for _ in range(10):
        try:
            urllib.request.urlopen(BASE_URL)
            return True
        except:
            time.sleep(1)
    return False

def test_flow():
    if not wait_for_server():
        print("Server not started")
        return

    print("1. Testing Setup...")
    status, res = make_request(f"{BASE_URL}/auth/setup", method="POST")
    print(f"Setup Response: {status} {res}")

    print("\n2. Testing Login (Admin)...")
    login_data = {"username": "vairavan", "password": "vairavan123"}
    status, res = make_request(f"{BASE_URL}/auth/login", method="POST", data=login_data)
    print(f"Login Response: {status}")
    
    if status == 200:
        print("Token received:", res.get("access_token")[:10] + "...")
        if res.get("role") == "admin":
            print("Role verification: SUCCESS")
        else:
            print("Role verification: FAILED")
    else:
        print(f"Login Failed: {res}")

    print("\n3. Testing Dynamic Content...")
    status, res = make_request(f"{BASE_URL}/content/login")
    print(f"Content Response: {status}")
    
    if status == 200:
        print(f"Received {len(res)} content items")
        titles = [item for item in res if item['key'] == 'title']
        if titles:
            print("Title found:", titles[0]['value'])
        else:
            print("Title key not found")
    else:
        print("Content Fetch Failed")

if __name__ == "__main__":
    test_flow()
