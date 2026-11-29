import asyncio
import logging
import os
import random
import uuid
from contextlib import suppress
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal, Optional

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, FastAPI, HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field
from pymongo import ASCENDING, DESCENDING, IndexModel
from starlette.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

import truco_engine as eng  # noqa: E402
from lobby import STAKE_MAP, filler_identities, lobby, prize_for  # noqa: E402

try:
    from backend.clerk_auth import clerk_router, require_user
except ModuleNotFoundError:
    from clerk_auth import clerk_router, require_user

client = AsyncIOMotorClient(os.environ['MONGO_URL'])
db = client[os.environ['DB_NAME']]

INDEXES: dict[str, list[IndexModel]] = {
    "users": [IndexModel([("user_id", ASCENDING)], name="user_id", unique=True)],
    "points": [IndexModel([("user_id", ASCENDING)], name="user_id", unique=True)],
    "matches": [IndexModel([("id", ASCENDING)], name="id", unique=True),
                IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="user_created"),
                IndexModel([("status", ASCENDING), ("stake", ASCENDING)], name="status_stake")],
    "wallet_tx": [IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="user_created")],
}

START_POINTS = 1000
DAILY_BONUS = 500
MAX_MATCHES_PER_HOUR = 30

async def ensure_indexes() -> None:
    for collection, models in INDEXES.items():
        for model in models:
            try:
                await db[collection].create_indexes([model])
            except Exception as exc:
                logging.getLogger(__name__).error("ensure_indexes(%s.%s): %s", collection, model.document["name"], exc)


app = FastAPI()
api = APIRouter(prefix="/api")


def now():
    return datetime.now(timezone.utc)


def iso(dt=None):
    return (dt or now()).isoformat()


def day_start():
    n = now()
    return (n - timedelta(hours=3)).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(hours=3)


# ---------- users / wallet ----------

DEFAULT_PROFILE = {"display_name": "Jogador", "last_bonus_at": None}


async def get_profile(user: dict = Depends(require_user)) -> dict:
    uid = user["user_id"]
    await db.users.update_one({"user_id": uid}, {"$setOnInsert": {"user_id": uid, **DEFAULT_PROFILE,
                                                                   "created_at": iso()}}, upsert=True)
    await db.points.update_one({"user_id": uid}, {"$setOnInsert": {"user_id": uid, "balance": START_POINTS}}, upsert=True)
    return await db.users.find_one({"user_id": uid}, {"_id": 0})


async def wallet_balance(uid):
    w = await db.points.find_one({"user_id": uid}, {"_id": 0})
    return w["balance"] if w else 0


async def add_tx(uid, kind, amount, **extra):
    bal = await wallet_balance(uid)
    await db.wallet_tx.insert_one({"id": str(uuid.uuid4()), "user_id": uid, "type": kind, "amount": amount,
                                   "balance_after": bal, "created_at": iso(), **extra})


async def credit(uid, amount, kind, **extra):
    await db.points.update_one({"user_id": uid}, {"$inc": {"balance": amount}})
    await add_tx(uid, kind, amount, **extra)


async def debit(uid, amount, kind, **extra):
    res = await db.points.update_one({"user_id": uid, "balance": {"$gte": amount}}, {"$inc": {"balance": -amount}})
    if res.modified_count != 1:
        return False
    await add_tx(uid, kind, -amount, **extra)
    return True


@api.get("/me")
async def me(p: dict = Depends(get_profile)):
    uid = p["user_id"]
    return {**p, "balance": await wallet_balance(uid), "bonus_available": bonus_available(p),
            "daily_bonus": DAILY_BONUS}


def bonus_available(p):
    return not p.get("last_bonus_at") or p["last_bonus_at"] < iso(now() - timedelta(hours=24))


@api.post("/points/daily")
async def daily_bonus(p: dict = Depends(get_profile)):
    res = await db.users.update_one(
        {"user_id": p["user_id"], "$or": [{"last_bonus_at": None}, {"last_bonus_at": {"$lt": iso(now() - timedelta(hours=24))}}]},
        {"$set": {"last_bonus_at": iso()}})
    if res.modified_count != 1:
        raise HTTPException(409, "Bônus diário já resgatado. Volte amanhã!")
    await credit(p["user_id"], DAILY_BONUS, "bonus", note="Bônus diário")
    return {"ok": True, "balance": await wallet_balance(p["user_id"])}


class ProfileIn(BaseModel):
    display_name: str = Field(min_length=1, max_length=30)


@api.put("/me")
async def update_me(body: ProfileIn, p: dict = Depends(get_profile)):
    await db.users.update_one({"user_id": p["user_id"]}, {"$set": {"display_name": body.display_name.strip()}})
    return {"ok": True}


# ---------- lobby ----------

async def real_counts():
    rows = await db.matches.find({"status": "playing"}, {"_id": 0, "stake": 1, "table_id": 1, "user_name": 1}).to_list(5000)
    out: dict = {}
    for r in rows:
        out.setdefault(r["stake"], {}).setdefault(r["table_id"], []).append(r.get("user_name") or "Jogador")
    return out


@api.get("/lobby")
async def get_lobby():
    return lobby(await real_counts())


# ---------- matches ----------

def public_match(doc, events=None):
    st = doc["state"]
    return {"id": doc["id"], "mode": doc["mode"], "stake": doc["stake"], "paid": doc["paid"],
            "table_id": doc["table_id"], "status": doc["status"], "prize": doc.get("prize", 0),
            "result": doc.get("result"), "view": eng.view(st, doc.get("user_name", "Você")),
            "events": events or []}


class MatchIn(BaseModel):
    mode: Literal["paulista", "mineiro"]
    table_id: str


@api.post("/matches")
async def create_match(body: MatchIn, p: dict = Depends(get_profile)):
    uid = p["user_id"]
    try:
        stake = int(body.table_id.split("-t")[0])
    except ValueError:
        raise HTTPException(400, "Mesa inválida")
    cfg = STAKE_MAP.get(stake)
    if not cfg:
        raise HTTPException(400, "Mesa inválida")
    if await db.matches.count_documents({"user_id": uid, "status": "playing"}):
        raise HTTPException(409, "Você já tem uma partida em andamento. Termine ou cancele antes de entrar em outra.")
    hour_ago = iso(now() - timedelta(hours=1))
    if await db.matches.count_documents({"user_id": uid, "created_at": {"$gte": hour_ago}}) >= MAX_MATCHES_PER_HOUR:
        raise HTTPException(429, "Muitas partidas em pouco tempo. Faça uma pausa e tente novamente mais tarde.")
    mid = str(uuid.uuid4())
    if cfg["paid"]:
        if not await debit(uid, stake, "entry", match_id=mid, note=f"Entrada mesa {cfg['label']}"):
            raise HTTPException(403, {"code": "balance", "message": "Pontos insuficientes para esta mesa. Resgate o bônus diário ou jogue uma mesa menor."})
    state = eng.new_match(body.mode)
    table_bots = filler_identities(body.table_id, 3, now())
    for seat, tb in zip(["1", "3", "2"], table_bots):
        state["bots"][seat]["name"] = tb["name"]
    doc = {"id": mid, "user_id": uid, "user_name": p.get("display_name") or "Você", "mode": body.mode,
           "stake": stake, "paid": cfg["paid"], "table_id": body.table_id,
           "prize": prize_for(stake) if cfg["paid"] else 0, "status": "playing", "state": state,
           "result": None, "version": 0, "created_at": iso(), "updated_at": iso()}
    await db.matches.insert_one(doc)
    rng = random.Random()
    events = []
    greeter = rng.choice([1, 2, 3])
    eng.emit(state, events, "chat", greeter, text=rng.choice(eng.CHAT["greet"]), delay=600, user_name=doc["user_name"])
    return public_match(doc, events)


async def load_match(mid, uid):
    doc = await db.matches.find_one({"id": mid, "user_id": uid}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Partida não encontrada")
    return doc


async def settle(doc):
    st = doc["state"]
    won = st["winner_team"] == 0
    result = "win" if won else "loss"
    res = await db.matches.update_one({"id": doc["id"], "status": "playing"},
                                      {"$set": {"status": "finished", "result": result, "updated_at": iso()}})
    if res.modified_count == 1 and doc["paid"] and won:
        await credit(doc["user_id"], doc["prize"], "prize", match_id=doc["id"], note="Prêmio da partida")
    doc["status"], doc["result"] = "finished", result


@api.get("/matches/active")
async def active_match(p: dict = Depends(get_profile)):
    doc = await db.matches.find_one({"user_id": p["user_id"], "status": "playing"}, {"_id": 0})
    return {"match": public_match(doc) if doc else None}


@api.get("/matches/{mid}")
async def get_match(mid: str, p: dict = Depends(get_profile)):
    return public_match(await load_match(mid, p["user_id"]))


class ActionIn(BaseModel):
    type: Literal["play", "truco", "respond"]
    index: Optional[int] = None
    answer: Optional[Literal["accept", "refuse", "raise"]] = None


@api.post("/matches/{mid}/action")
async def match_action(mid: str, body: ActionIn, p: dict = Depends(get_profile)):
    doc = await load_match(mid, p["user_id"])
    if doc["status"] != "playing":
        raise HTTPException(409, "Partida encerrada")
    events = []
    try:
        eng.user_action(doc["state"], body.model_dump(), events, random.Random(), doc["user_name"])
    except ValueError as e:
        raise HTTPException(400, str(e))
    v = doc.get("version", 0)
    res = await db.matches.update_one({"id": mid, "version": {"$in": [v, None] if v == 0 else [v]}},
                                      {"$set": {"state": doc["state"], "updated_at": iso(), "version": v + 1}})
    if res.modified_count != 1:
        raise HTTPException(409, "Jogada simultânea ignorada. Atualize a mesa.")
    if doc["state"]["status"] == "finished":
        await settle(doc)
    return public_match(doc, events)


@api.post("/matches/{mid}/cancel")
async def cancel_match(mid: str, p: dict = Depends(get_profile)):
    doc = await load_match(mid, p["user_id"])
    if doc["status"] != "playing":
        raise HTTPException(409, "Partida já encerrada")
    if doc["state"]["cards_played"] == 0:
        res = await db.matches.update_one({"id": mid, "status": "playing"},
                                          {"$set": {"status": "cancelled", "result": "cancelled", "updated_at": iso()}})
        if res.modified_count == 1 and doc["paid"]:
            await credit(p["user_id"], doc["stake"], "refund", match_id=mid, note="Reembolso de entrada (cancelada)")
        return {"status": "cancelled", "refunded": doc["paid"]}
    doc["state"]["status"], doc["state"]["winner_team"] = "finished", 1
    await db.matches.update_one({"id": mid}, {"$set": {"state": doc["state"]}})
    await settle(doc)
    await db.matches.update_one({"id": mid}, {"$set": {"result": "forfeit"}})
    return {"status": "forfeit", "refunded": False}


@api.get("/history")
async def history(p: dict = Depends(get_profile)):
    uid = p["user_id"]
    matches = await db.matches.find({"user_id": uid}, {"_id": 0, "state": 0}).sort("created_at", -1).to_list(50)
    tx = await db.wallet_tx.find({"user_id": uid}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return {"matches": matches, "transactions": tx}


@api.get("/")
async def root():
    return {"message": "TrucoOnline API"}


app.include_router(api)
app.include_router(clerk_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')


@app.on_event("startup")
async def start_index_build():
    app.state.index_task = asyncio.create_task(ensure_indexes())


@app.on_event("shutdown")
async def shutdown_db_client():
    app.state.index_task.cancel()
    with suppress(asyncio.CancelledError):
        await app.state.index_task
    client.close()
