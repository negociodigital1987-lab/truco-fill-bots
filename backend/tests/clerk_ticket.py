# Prints a Clerk sign-in ticket for the main test user (ticket only, never the secret)
import os, sys, requests
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
uid = sys.argv[1] if len(sys.argv) > 1 else "user_3MlaI404yWUbiKtyQA7J9YVn76M"
r = requests.post("https://api.clerk.com/v1/sign_in_tokens",
                  headers={"Authorization": f"Bearer {os.environ['CLERK_SECRET_KEY']}", "User-Agent": "truco-tests"},
                  json={"user_id": uid, "expires_in_seconds": 3600})
print(r.json()["token"])
