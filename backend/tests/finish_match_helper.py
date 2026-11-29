# Helper: plays a full 10-pts match for main test user via API and prints match id + result
import sys
sys.path.insert(0, "/app/backend/tests")
from conftest import BASE_URL, MAIN_UID, make_client
API = f"{BASE_URL}/api"
c = make_client(MAIN_UID)
a = c.get(f"{API}/matches/active").json().get("match")
if a:
    c.post(f"{API}/matches/{a['id']}/cancel")
m = c.post(f"{API}/matches", json={"mode": "paulista", "table_id": "10-t2"}).json()
mid, v, st = m["id"], m["view"], m["status"]
while st == "playing":
    body = {"type": "respond", "answer": "accept"} if v["must_respond"] else {"type": "play", "index": 0}
    d = c.post(f"{API}/matches/{mid}/action", json=body).json()
    v, st = d["view"], d["status"]
print(mid, c.get(f"{API}/matches/{mid}").json()["result"], c.get(f"{API}/me").json()["balance"])
