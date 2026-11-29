# Shared fixtures: Clerk session tokens for test users (via Clerk Backend API), Mongo access
import os
import uuid
import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
CLERK_API = "https://api.clerk.com/v1"
SK = os.environ["CLERK_SECRET_KEY"]
H = {"Authorization": f"Bearer {SK}", "User-Agent": "truco-tests", "Content-Type": "application/json"}
MAIN_UID = "user_3MlaI404yWUbiKtyQA7J9YVn76M"


def clerk_token(user_id):
    s = requests.post(f"{CLERK_API}/sessions", headers=H, json={"user_id": user_id}, timeout=20)
    s.raise_for_status()
    t = requests.post(f"{CLERK_API}/sessions/{s.json()['id']}/tokens", headers=H, json={"expires_in_seconds": 3600},
                      timeout=20)
    t.raise_for_status()
    return t.json()["jwt"]


def make_client(uid):
    c = requests.Session()
    c.headers.update({"Authorization": f"Bearer {clerk_token(uid)}", "Content-Type": "application/json"})
    return c


@pytest.fixture(scope="session")
def mdb():
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"].strip('"')]


@pytest.fixture(scope="session")
def main_client():
    return make_client(MAIN_UID)


@pytest.fixture(scope="session")
def fresh_user():
    """Fresh clerk_test user for compliance tests; deleted afterwards."""
    email = f"jogador+clerk_test_{uuid.uuid4().hex[:6]}@example.com"
    r = requests.post(f"{CLERK_API}/users", headers=H, json={"email_address": [email], "password": "Test-pass-12345!X",
                                                              "skip_password_checks": True}, timeout=20)
    r.raise_for_status()
    uid = r.json()["id"]
    yield uid
    requests.delete(f"{CLERK_API}/users/{uid}", headers=H, timeout=20)
