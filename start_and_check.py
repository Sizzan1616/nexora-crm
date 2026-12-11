"""Start app in background and check health."""
import subprocess
import time
import urllib.request
import json
import sys
import os

os.chdir(r'C:\Users\Admin\.gemini\antigravity\scratch\Smart-AI-CRM')
python = r'.venv\Scripts\python.exe'

# Start server
proc = subprocess.Popen([python, 'run.py'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print(f"Server PID: {proc.pid}")
time.sleep(5)

# Check health
try:
    r = urllib.request.urlopen('http://127.0.0.1:5000/api/health', timeout=5)
    data = json.loads(r.read())
    print(f"Health: {data}")
    
    r2 = urllib.request.urlopen('http://127.0.0.1:5000/api/health/database', timeout=5)
    data2 = json.loads(r2.read())
    print(f"DB Health: {data2}")
    print("[OK] App is running and healthy!")
except Exception as e:
    print(f"[ERROR] {e}")
finally:
    proc.terminate()
    print("Server stopped.")
