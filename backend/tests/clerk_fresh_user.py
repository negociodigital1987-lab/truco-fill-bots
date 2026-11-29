# Creates a fresh TEST clerk_test user and prints "<user_id> <ticket>"; pass "delete <uid>" to remove
import os, sys, uuid, requests
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
H = {"Authorization": f"Bearer {os.environ['CLERK_SECRET_KEY']}", "User-Agent": "truco-tests"}
if len(sys.argv) > 2 and sys.argv[1] == "delete":
    print(requests.delete(f"https://api.clerk.com/v1/users/{sys.argv[2]}", headers=H).status_code)
    sys.exit()
email = f"jogador+clerk_test_{uuid.uuid4().hex[:6]}@example.com"
u = requests.post("https://api.clerk.com/v1/users", headers=H,
                  json={"email_address": [email], "password": "Test-pass-12345!X", "first_name": "TEST_Fresh"}).json()
t = requests.post("https://api.clerk.com/v1/sign_in_tokens", headers=H, json={"user_id": u["id"]}).json()
print(u["id"], t["token"])
