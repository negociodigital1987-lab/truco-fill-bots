# Backend regression tests for TrucoOnline POINTS version: lobby (no bot leak), points/bonus, matches, removed routes
import json
import requests
import pytest
from conftest import BASE_URL, MAIN_UID, make_client

API = f"{BASE_URL}/api"
LEAK_KEYS = ["is_bot", "fillers", "filler_limit", "day_factor", "total_fillers", "bots", "speed", "profile"]
STAKES = [0, 10, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 50000]


def has_leak(obj):
    s = json.dumps(obj)
    return [k for k in LEAK_KEYS if f'"{k}"' in s]


def cancel_active(c):
    m = c.get(f"{API}/matches/active").json().get("match")
    if m:
        c.post(f"{API}/matches/{m['id']}/cancel")


def play_to_end(c, match, max_steps=500):
    mid, view, status, steps = match["id"], match["view"], match["status"], 0
    while status == "playing" and steps < max_steps:
        steps += 1
        if view["must_respond"]:
            r = c.post(f"{API}/matches/{mid}/action", json={"type": "respond", "answer": "accept"})
        elif view["can_play"]:
            r = c.post(f"{API}/matches/{mid}/action", json={"type": "play", "index": 0})
        else:
            pytest.fail(f"Stuck: {view}")
        assert r.status_code == 200, r.text
        d = r.json()
        assert not has_leak(d), has_leak(d)
        view, status = d["view"], d["status"]
    return status, view, steps


# --- Lobby
class TestLobby:
    def test_lobby_structure_no_leak(self):
        r = requests.get(f"{API}/lobby")
        assert r.status_code == 200
        d = r.json()
        assert [g["stake"] for g in d["stakes"]] == STAKES
        assert not has_leak(d), has_leak(d)
        for g in d["stakes"]:
            assert g["prize"] == 2 * g["stake"]
            assert isinstance(g["label"], str) and g["label"]
            assert g["online"] == sum(t["online"] for t in g["tables_list"])
            for t in g["tables_list"]:
                assert t["free_seats"] >= 1
                assert t["online"] == len(t["players"])
                assert all(set(p.keys()) == {"name"} for p in t["players"])
        assert d["stakes"][0]["label"] == "Treino"


# --- Removed routes
class TestRemoved:
    @pytest.mark.parametrize("method,path", [("get", "/payments/packages"), ("post", "/payments/checkout"),
                                             ("get", "/payments/status/cs_x"), ("post", "/me/compliance"),
                                             ("post", "/me/limits"), ("post", "/stripe/webhook")])
    def test_removed(self, method, path):
        r = getattr(requests, method)(f"{API}{path}", json={})
        assert r.status_code in (404, 405), f"{path}: {r.status_code}"


# --- Auth
class TestAuth:
    @pytest.mark.parametrize("method,path", [("get", "/me"), ("post", "/matches"), ("get", "/history"),
                                             ("get", "/matches/active"), ("post", "/points/daily")])
    def test_protected_401(self, method, path):
        assert getattr(requests, method)(f"{API}{path}", json={}).status_code == 401


# --- Fresh user points
class TestFreshPoints:
    def test_start_and_daily(self, fresh_user):
        c = make_client(fresh_user)
        me = c.get(f"{API}/me").json()
        assert me["balance"] == 1000 and me["bonus_available"] is True
        assert not any(k in me for k in ["compliance_ok", "max_entry", "daily_loss_limit"])
        r = c.post(f"{API}/points/daily")
        assert r.status_code == 200 and r.json()["balance"] == 1500
        r2 = c.post(f"{API}/points/daily")
        assert r2.status_code == 409
        me = c.get(f"{API}/me").json()
        assert me["balance"] == 1500 and me["bonus_available"] is False
        h = c.get(f"{API}/history").json()
        assert any(t["type"] == "bonus" and t["amount"] == 500 for t in h["transactions"])
        # insufficient points
        r = c.post(f"{API}/matches", json={"mode": "paulista", "table_id": "2500-t1"})
        assert r.status_code == 403 and r.json()["detail"]["code"] == "balance"
        assert "insuficientes" in r.json()["detail"]["message"]


# --- Points matches (main user; balance restored)
class TestPointsMatch:
    @pytest.fixture(autouse=True)
    def restore(self, main_client, mdb):
        cancel_active(main_client)
        orig = mdb.points.find_one({"user_id": MAIN_UID})["balance"]
        yield
        cancel_active(main_client)
        mdb.points.update_one({"user_id": MAIN_UID}, {"$set": {"balance": orig}})

    def test_invalid_table(self, main_client):
        assert main_client.post(f"{API}/matches", json={"mode": "paulista", "table_id": "777-t1"}).status_code == 400
        assert main_client.post(f"{API}/matches", json={"mode": "paulista", "table_id": "abc"}).status_code == 400
        assert main_client.post(f"{API}/matches", json={"mode": "xx", "table_id": "0-t1"}).status_code == 422

    def test_cancel_refund(self, main_client, mdb):
        mdb.points.update_one({"user_id": MAIN_UID}, {"$set": {"balance": 10000}})
        r = main_client.post(f"{API}/matches", json={"mode": "paulista", "table_id": "100-t1"})
        assert r.status_code == 200, r.text
        m = r.json()
        assert m["paid"] and m["prize"] == 200 and m["stake"] == 100
        assert not has_leak(m), has_leak(m)
        assert all(set(p.keys()) <= {"seat", "team", "name", "cards_left"} for p in m["view"]["players"])
        assert main_client.get(f"{API}/me").json()["balance"] == 9900
        assert main_client.post(f"{API}/matches", json={"mode": "paulista", "table_id": "0-t1"}).status_code == 409
        c = main_client.post(f"{API}/matches/{m['id']}/cancel").json()
        assert c["status"] == "cancelled" and c["refunded"] is True
        assert main_client.get(f"{API}/me").json()["balance"] == 10000
        assert main_client.post(f"{API}/matches/{m['id']}/cancel").status_code == 409

    def test_forfeit_after_card(self, main_client, mdb):
        mdb.points.update_one({"user_id": MAIN_UID}, {"$set": {"balance": 10000}})
        m = main_client.post(f"{API}/matches", json={"mode": "mineiro", "table_id": "100-t2"}).json()
        assert main_client.post(f"{API}/matches/{m['id']}/action", json={"type": "play", "index": 0}).status_code == 200
        c = main_client.post(f"{API}/matches/{m['id']}/cancel").json()
        assert c["status"] == "forfeit" and c["refunded"] is False
        assert main_client.get(f"{API}/me").json()["balance"] == 9900

    def test_full_points_match_settlement(self, main_client, mdb):
        mdb.points.update_one({"user_id": MAIN_UID}, {"$set": {"balance": 10000}})
        m = main_client.post(f"{API}/matches", json={"mode": "paulista", "table_id": "500-t3"}).json()
        v = m["view"]
        if v["can_truco"]:
            r = main_client.post(f"{API}/matches/{m['id']}/action", json={"type": "truco"})
            assert r.status_code == 200
            m = r.json()
        status, view, _ = play_to_end(main_client, m)
        assert status == "finished" and max(view["scores"]) >= 12
        g = main_client.get(f"{API}/matches/{m['id']}").json()
        bal = main_client.get(f"{API}/me").json()["balance"]
        assert bal == (9500 + 1000 if g["result"] == "win" else 9500), (g["result"], bal)
        h = main_client.get(f"{API}/history").json()
        assert any(x["id"] == m["id"] for x in h["matches"])

    def test_free_match_full(self, main_client):
        bal = main_client.get(f"{API}/me").json()["balance"]
        m = main_client.post(f"{API}/matches", json={"mode": "mineiro", "table_id": "0-t1"}).json()
        assert m["paid"] is False and m["prize"] == 0
        status, view, _ = play_to_end(main_client, m)
        assert status == "finished"
        assert main_client.get(f"{API}/me").json()["balance"] == bal
