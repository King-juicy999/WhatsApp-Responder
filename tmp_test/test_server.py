import sys
import time
import threading

sys.path.insert(0, 'C:/Users/Williams/Documents/WhatsApp-Responder')

from app.main import app
import uvicorn

def run_app():
    uvicorn.run(app, host='127.0.0.1', port=9000, log_level='error')

t = threading.Thread(target=run_app, daemon=True)
t.start()
time.sleep(3)

import urllib.request

print("=== Testing /docs endpoint ===")
try:
    with urllib.request.urlopen('http://127.0.0.1:9000/docs') as r:
        print('Status:', r.status)
        content = r.read().decode('utf-8')
        print('Contains CDN:', 'cdn.jsdelivr.net' in content)
        print('Contains Google Fonts:', 'fonts.googleapis.com' in content)
        print('Contains /static:', '/static' in content)
except Exception as e:
    print('Error:', e)

print()
print("=== Testing /redoc endpoint ===")
try:
    with urllib.request.urlopen('http://127.0.0.1:9000/redoc') as r:
        print('Status:', r.status)
        content = r.read().decode('utf-8')
        print('Contains CDN:', 'cdn.jsdelivr.net' in content)
        print('Contains Google Fonts:', 'fonts.googleapis.com' in content)
        print('Contains /static:', '/static' in content)
except Exception as e:
    print('Error:', e)