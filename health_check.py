"""Quick health check script."""
import urllib.request
import json
try:
    r = urllib.request.urlopen('http://127.0.0.1:5000/api/health', timeout=3)
    data = json.loads(r.read())
    print(f"Health: {data}")
    r2 = urllib.request.urlopen('http://127.0.0.1:5000/api/health/database', timeout=3)
    data2 = json.loads(r2.read())
    print(f"DB Health: {data2}")
    print("[OK] App is running and healthy!")
except Exception as e:
    print(f"[ERROR] {e}")
