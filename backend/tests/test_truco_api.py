# Backend regression tests for TrucoOnline filler: lobby, auth, compliance, matches (free/paid), payments
import requests
import pytest
from conftest import BASE_URL, MAIN_UID, make_client

API = f"{BASE_URL}/api"


def cancel_active(c):
    m = c.get(f"{API}/matches/active").json().get("match")
    if m:
        c.post(f"{API}/matches/{m['id']}/cancel")


def play_to_end(c, match, max_steps=400):
    mid = match["id"]
    view = match["view"]
    status = match["status"]
    steps = 0
    while status == "playing" and steps < max_steps:
        steps += 1
        if view["must_respond"]:
            r = c.post(f"{API}/matches/{mid}/action", json={"type": "respond", "answer": "accept"})
        elif view["can_play"]:
            r = c.post(f"{API}/matches/{mid}/action", json={"type": "play", "index": 0})
        else:
            pytest.fail(f"Stuck: user cannot act. view={view}")
        assert r.status_code == 200, r.text
        d = r.json()
        assert isinstance(d["events"], list)
        view, status = d["view"], d["status"]
    return status, view, steps


# --- Lobby
class TestLobby:
    def test_lobby_structure(self):
        r = requests.get(f"{API}/lobby")
        assert r.status_code == 200
        d = r.json()
        assert len(d["stakes"]) == 11
        for g in d["stakes"]:
            assert g["tables_list"], g["stake"]
            assert g["total_fillers"] <= g["filler_limit"]
            for t in g["tables_list"]:
                assert t["free_seats"] >= 1
                assert len(t["bots"]) == t["fillers"]
                assert all(b["is_bot"] for b in t["bots"])
        assert d["stakes"][0]["stake"] == 0 and d["stakes"][-1]["stake"] == 50000000


# --- Auth
class TestAuth:
    @pytest.mark.parametrize("method,path", [("get", "/me"), ("post", "/matches"), ("get", "/history"),
                                             ("post", "/payments/checkout"), ("get", "/matches/active"),
                                             ("post", "/me/limits"), ("post", "/me/compliance")])
    def test_protected_401(self, method, path):
        r = getattr(requests, method)(f"{API}{path}", json={})
        assert r.status_code == 401, f"{path}: {r.status_code}"

    def test_me(self, main_client):
        d = main_client.get(f"{API}/me").json()
        assert d["user_id"] == MAIN_UID and d["compliance_ok"] is True and "balance" in d


# --- Compliance
class TestCompliance:
    def test_compliance_flow(self, fresh_user):
        c = make_client(fresh_user)
        me = c.get(f"{API}/me").json()
        assert me["compliance_ok"] is False and me["balance"] == 0
        # paid blocked without compliance
        r = c.post(f"{API}/matches", json={"mode": "paulista", "table_id": "25-t1"})
        assert r.status_code == 403 and r.json()["detail"]["code"] == "compliance"
        r = c.post(f"{API}/payments/checkout", json={"package_id": "dep_10", "origin_url": BASE_URL})
        assert r.status_code == 403
        r = c.post(f"{API}/me/compliance", json={"birth_date": "2012-01-01", "country": "BR", "state": "SP", "accept_terms": True})
        assert r.status_code == 403
        r = c.post(f"{API}/me/compliance", json={"birth_date": "1990-01-01", "country": "AR", "state": "BA", "accept_terms": True})
        assert r.status_code == 403
        r = c.post(f"{API}/me/compliance", json={"birth_date": "1990-01-01", "country": "BR", "state": "SP", "accept_terms": False})
        assert r.status_code == 400
        r = c.post(f"{API}/me/compliance", json={"birth_date": "bad", "country": "BR", "state": "SP", "accept_terms": True})
        assert r.status_code == 400
        r = c.post(f"{API}/me/compliance", json={"birth_date": "1990-01-01", "country": "BR", "state": "rj", "accept_terms": True})
        assert r.status_code == 200
        me = c.get(f"{API}/me").json()
        assert me["compliance_ok"] is True and me["state"] == "RJ"
        # balance 0 -> balance block
        r = c.post(f"{API}/matches", json={"mode": "paulista", "table_id": "25-t1"})
        assert r.status_code == 403 and r.json()["detail"]["code"] == "balance"


# --- Paid blocks and paid match flow (main user; balance restored)
class TestPaid:
    @pytest.fixture(autouse=True)
    def restore(self, main_client, mdb):
        cancel_active(main_client)
        orig = mdb.wallets.find_one({"user_id": MAIN_UID})["balance"]
        orig_user = mdb.users.find_one({"user_id": MAIN_UID}, {"_id": 0, "max_entry": 1, "daily_loss_limit": 1})
        yield
        cancel_active(main_client)
        mdb.wallets.update_one({"user_id": MAIN_UID}, {"$set": {"balance": orig}})
        mdb.users.update_one({"user_id": MAIN_UID}, {"$set": orig_user})

    def test_platform_limit(self, main_client):
        r = main_client.post(f"{API}/matches", json={"mode": "paulista", "table_id": "50000000-t1"})
        assert r.status_code == 403 and r.json()["detail"]["code"] == "platform_limit"

    def test_user_limit(self, main_client, mdb):
        mdb.users.update_one({"user_id": MAIN_UID}, {"$set": {"max_entry": 100}})
        r = main_client.post(f"{API}/matches", json={"mode": "paulista", "table_id": "200-t1"})
        assert r.status_code == 403 and r.json()["detail"]["code"] == "user_limit"

    def test_insufficient_balance(self, main_client, mdb):
        mdb.wallets.update_one({"user_id": MAIN_UID}, {"$set": {"balance": 10}})
        r = main_client.post(f"{API}/matches", json={"mode": "paulista", "table_id": "25-t1"})
        assert r.status_code == 403 and r.json()["detail"]["code"] == "balance"

    def test_invalid_table(self, main_client):
        assert main_client.post(f"{API}/matches", json={"mode": "paulista", "table_id": "777-t1"}).status_code == 400
        assert main_client.post(f"{API}/matches", json={"mode": "paulista", "table_id": "abc"}).status_code == 400
        assert main_client.post(f"{API}/matches", json={"mode": "xx", "table_id": "0-t1"}).status_code == 422

    def test_cancel_refund_and_409(self, main_client, mdb):
        mdb.wallets.update_one({"user_id": MAIN_UID}, {"$set": {"balance": 10000}})
        r = main_client.post(f"{API}/matches", json={"mode": "paulista", "table_id": "100-t1"})
        assert r.status_code == 200, r.text
        m = r.json()
        assert m["paid"] and m["prize"] == 180
        assert main_client.get(f"{API}/me").json()["balance"] == 9900
        r2 = main_client.post(f"{API}/matches", json={"mode": "paulista", "table_id": "0-t1"})
        assert r2.status_code == 409
        c = main_client.post(f"{API}/matches/{m['id']}/cancel").json()
        assert c["status"] == "cancelled" and c["refunded"] is True
        assert main_client.get(f"{API}/me").json()["balance"] == 10000
        assert main_client.post(f"{API}/matches/{m['id']}/cancel").status_code == 409

    def test_forfeit_after_card(self, main_client, mdb):
        mdb.wallets.update_one({"user_id": MAIN_UID}, {"$set": {"balance": 10000}})
        m = main_client.post(f"{API}/matches", json={"mode": "mineiro", "table_id": "100-t2"}).json()
        r = main_client.post(f"{API}/matches/{m['id']}/action", json={"type": "play", "index": 0})
        assert r.status_code == 200
        c = main_client.post(f"{API}/matches/{m['id']}/cancel").json()
        assert c["status"] == "forfeit" and c["refunded"] is False
        assert main_client.get(f"{API}/me").json()["balance"] == 9900
        g = main_client.get(f"{API}/matches/{m['id']}").json()
        assert g["status"] == "finished" and g["result"] == "forfeit"

    def test_paid_full_match_settlement(self, main_client, mdb):
        mdb.wallets.update_one({"user_id": MAIN_UID}, {"$set": {"balance": 10000}})
        m = main_client.post(f"{API}/matches", json={"mode": "paulista", "table_id": "100-t3"}).json()
        status, view, _ = play_to_end(main_client, m)
        assert status == "finished"
        g = main_client.get(f"{API}/matches/{m['id']}").json()
        bal = main_client.get(f"{API}/me").json()["balance"]
        if g["result"] == "win":
            assert bal == 9900 + 180
        else:
            assert bal == 9900
        assert max(view["scores"]) == 12


# --- Free match play
class TestFreeMatch:
    @pytest.mark.parametrize("mode", ["paulista", "mineiro"])
    def test_free_match_full(self, main_client, mode):
        cancel_active(main_client)
        r = main_client.post(f"{API}/matches", json={"mode": mode, "table_id": "0-t1"})
        assert r.status_code == 200, r.text
        m = r.json()
        assert m["paid"] is False and m["stake"] == 0
        v = m["view"]
        assert len(v["my_cards"]) == 3 and sum(p["is_bot"] for p in v["players"]) == 3
        assert (v["vira"] is not None) == (mode == "paulista")
        assert v["value"] == (1 if mode == "paulista" else 2)
        # illegal actions
        mid = m["id"]
        assert main_client.post(f"{API}/matches/{mid}/action", json={"type": "play", "index": 9}).status_code == 400
        assert main_client.post(f"{API}/matches/{mid}/action", json={"type": "respond", "answer": "accept"}).status_code == 400
        # truco call
        if v["can_truco"]:
            r = main_client.post(f"{API}/matches/{mid}/action", json={"type": "truco"})
            assert r.status_code == 200
            m = r.json()
        status, view, steps = play_to_end(main_client, m)
        assert status == "finished", f"not finished after {steps}"
        assert max(view["scores"]) == 12
        assert main_client.post(f"{API}/matches/{mid}/action", json={"type": "play", "index": 0}).status_code == 409
        h = main_client.get(f"{API}/history").json()
        assert any(x["id"] == mid for x in h["matches"])

    def test_404_other_match(self, main_client):
        assert main_client.get(f"{API}/matches/nonexistent").status_code == 404


# --- Payments
class TestPayments:
    def test_packages(self):
        d = requests.get(f"{API}/payments/packages").json()
        assert [p["id"] for p in d["packages"]] == ["dep_10", "dep_25", "dep_50", "dep_100", "dep_200", "dep_500"]

    def test_checkout_and_status(self, main_client, mdb):
        bal = main_client.get(f"{API}/me").json()["balance"]
        r = main_client.post(f"{API}/payments/checkout", json={"package_id": "dep_10", "origin_url": BASE_URL})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["checkout_url"].startswith("https://checkout.stripe.com") and d["session_id"].startswith("cs_")
        s = requests.get(f"{API}/payments/status/{d['session_id']}").json()
        assert s["payment_status"] == "pending"
        assert main_client.get(f"{API}/me").json()["balance"] == bal
        assert main_client.post(f"{API}/payments/checkout", json={"package_id": "dep_x", "origin_url": BASE_URL}).status_code == 400
        assert requests.get(f"{API}/payments/status/cs_fake").status_code == 404
        mdb.payment_transactions.delete_one({"session_id": d["session_id"]})

    def test_webhook_bad_signature(self):
        r = requests.post(f"{API}/stripe/webhook", data=b"{}", headers={"stripe-signature": "bad"})
        assert r.status_code == 400

    def test_limits(self, main_client, mdb):
        orig = mdb.users.find_one({"user_id": MAIN_UID}, {"_id": 0, "max_entry": 1, "daily_loss_limit": 1})
        assert main_client.post(f"{API}/me/limits", json={"max_entry": 10, "daily_loss_limit": 1000}).status_code == 422
        r = main_client.post(f"{API}/me/limits", json={"max_entry": 5000, "daily_loss_limit": 20000})
        assert r.status_code == 200
        me = main_client.get(f"{API}/me").json()
        assert me["max_entry"] == 5000 and me["daily_loss_limit"] == 20000
        mdb.users.update_one({"user_id": MAIN_UID}, {"$set": orig})
