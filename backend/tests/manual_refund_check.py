# One-off: refund my TEST deposit via API, then verify status + balance (run manually with session id arg)
import sys
import requests
from conftest import BASE_URL, MAIN_UID, make_client

sid = sys.argv[1]
c = make_client(MAIN_UID)
b0 = c.get(f"{BASE_URL}/api/me").json()["balance"]
r = c.post(f"{BASE_URL}/api/payments/refund/{sid}")
print("refund:", r.status_code, r.text)
print("balance:", b0, "->", c.get(f"{BASE_URL}/api/me").json()["balance"])
print("status:", requests.get(f"{BASE_URL}/api/payments/status/{sid}").json())
r2 = c.post(f"{BASE_URL}/api/payments/refund/{sid}")
print("second refund:", r2.status_code, r2.text)
