import asyncio
import logging
import os
import random
import uuid
from contextlib import suppress
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal, Optional

import stripe
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field
from pymongo import ASCENDING, DESCENDING, IndexModel
from starlette.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

import truco_engine as eng  # noqa: E402
from lobby import STAKE_MAP, filler_identities, lobby, prize_for, RAKE  # noqa: E402

try:
    from backend.clerk_auth import clerk_router, require_user
except ModuleNotFoundError:
    from clerk_auth import clerk_router, require_user

client = AsyncIOMotorClient(os.environ['MONGO_URL'])
db = client[os.environ['DB_NAME']]
stripe.api_key = os.environ.get("STRIPE_SECRET_KEY") or "sk_test_emergent"
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")

INDEXES: dict[str, list[IndexModel]] = {
    "users": [IndexModel([("user_id", ASCENDING)], name="user_id", unique=True)],
    "wallets": [IndexModel([("user_id", ASCENDING)], name="user_id", unique=True)],
    "matches": [IndexModel([("id", ASCENDING)], name="id", unique=True),
                IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="user_created"),
                IndexModel([("status", ASCENDING), ("stake", ASCENDING)], name="status_stake")],
    "wallet_tx": [IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="user_created")],
    "payment_transactions": [IndexModel([("session_id", ASCENDING)], name="session_id", unique=True),
                             IndexModel([("user_id", ASCENDING)], name="user_id")],
}

PLATFORM_MAX_ENTRY = 100000  # R$ 1.000 — acima disso exige verificação reforçada
DAILY_DEPOSIT_LIMIT = 100000
MAX_MATCHES_PER_HOUR = 30
PACKAGES = {"dep_10": 1000, "dep_25": 2500, "dep_50": 5000, "dep_100": 10000, "dep_200": 20000, "dep_500": 50000}
TAX_MODE = "diy"  # BR account: Stripe Tax inactive, Managed Payments unavailable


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

DEFAULT_PROFILE = {"display_name": "Jogador", "age_confirmed": False, "country": None, "state": None,
                   "terms_accepted_at": None, "max_entry": 20000, "daily_loss_limit": 50000,
                   "self_excluded_until": None}


async def get_profile(user: dict = Depends(require_user)) -> dict:
    uid = user["user_id"]
    await db.users.update_one({"user_id": uid}, {"$setOnInsert": {"user_id": uid, **DEFAULT_PROFILE,
                                                                   "created_at": iso()}}, upsert=True)
    await db.wallets.update_one({"user_id": uid}, {"$setOnInsert": {"user_id": uid, "balance": 0}}, upsert=True)
    return await db.users.find_one({"user_id": uid}, {"_id": 0})


async def wallet_balance(uid):
    w = await db.wallets.find_one({"user_id": uid}, {"_id": 0})
    return w["balance"] if w else 0


async def add_tx(uid, kind, amount, **extra):
    bal = await wallet_balance(uid)
    await db.wallet_tx.insert_one({"id": str(uuid.uuid4()), "user_id": uid, "type": kind, "amount": amount,
                                   "balance_after": bal, "created_at": iso(), **extra})


async def credit(uid, amount, kind, **extra):
    await db.wallets.update_one({"user_id": uid}, {"$inc": {"balance": amount}})
    await add_tx(uid, kind, amount, **extra)


async def debit(uid, amount, kind, **extra):
    res = await db.wallets.update_one({"user_id": uid, "balance": {"$gte": amount}}, {"$inc": {"balance": -amount}})
    if res.modified_count != 1:
        return False
    await add_tx(uid, kind, -amount, **extra)
    return True


async def today_loss(uid):
    rows = await db.wallet_tx.find({"user_id": uid, "created_at": {"$gte": day_start().isoformat()},
                                    "type": {"$in": ["entry", "prize", "refund"]}}, {"_id": 0, "amount": 1}).to_list(5000)
    return max(0, -sum(r["amount"] for r in rows))


def compliance_ok(p):
    return bool(p.get("age_confirmed") and p.get("country") == "BR" and p.get("terms_accepted_at"))


@api.get("/me")
async def me(p: dict = Depends(get_profile)):
    uid = p["user_id"]
    return {**p, "balance": await wallet_balance(uid), "today_loss": await today_loss(uid),
            "compliance_ok": compliance_ok(p), "platform_max_entry": PLATFORM_MAX_ENTRY}


class ProfileIn(BaseModel):
    display_name: str = Field(min_length=1, max_length=30)


@api.put("/me")
async def update_me(body: ProfileIn, p: dict = Depends(get_profile)):
    await db.users.update_one({"user_id": p["user_id"]}, {"$set": {"display_name": body.display_name.strip()}})
    return {"ok": True}


class ComplianceIn(BaseModel):
    birth_date: str
    country: str
    state: str = Field(min_length=2, max_length=2)
    accept_terms: bool


@api.post("/me/compliance")
async def set_compliance(body: ComplianceIn, p: dict = Depends(get_profile)):
    try:
        bd = datetime.strptime(body.birth_date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(400, "Data de nascimento inválida")
    today = now().date()
    age = today.year - bd.year - ((today.month, today.day) < (bd.month, bd.day))
    if age < 18:
        raise HTTPException(403, "Mesas pagas são exclusivas para maiores de 18 anos.")
    if body.country != "BR":
        raise HTTPException(403, "Mesas pagas estão disponíveis apenas para residentes no Brasil.")
    if not body.accept_terms:
        raise HTTPException(400, "É preciso aceitar os termos de jogo responsável.")
    await db.users.update_one({"user_id": p["user_id"]}, {"$set": {
        "age_confirmed": True, "birth_date": body.birth_date, "country": "BR", "state": body.state.upper(),
        "terms_accepted_at": iso()}})
    return {"ok": True}


class LimitsIn(BaseModel):
    max_entry: int = Field(ge=25, le=PLATFORM_MAX_ENTRY)
    daily_loss_limit: int = Field(ge=100, le=500000)
    self_exclude_days: int = Field(0, ge=0, le=365)


@api.post("/me/limits")
async def set_limits(body: LimitsIn, p: dict = Depends(get_profile)):
    upd = {"max_entry": body.max_entry, "daily_loss_limit": body.daily_loss_limit}
    if body.self_exclude_days:
        upd["self_excluded_until"] = iso(now() + timedelta(days=body.self_exclude_days))
    await db.users.update_one({"user_id": p["user_id"]}, {"$set": upd})
    return {"ok": True}


# ---------- lobby ----------

async def real_counts():
    rows = await db.matches.find({"status": "playing"}, {"_id": 0, "stake": 1, "table_id": 1}).to_list(5000)
    out: dict = {}
    for r in rows:
        out.setdefault(r["stake"], {}).setdefault(r["table_id"], 0)
        out[r["stake"]][r["table_id"]] += 1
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


def paid_block_reason(p, stake, balance, loss, now_dt):
    if not compliance_ok(p):
        return "compliance", "Confirme idade (18+) e residência no Brasil antes de jogar em mesas pagas."
    if p.get("self_excluded_until") and p["self_excluded_until"] > now_dt.isoformat():
        return "self_excluded", "Você está em pausa voluntária (autoexclusão) até " + p["self_excluded_until"][:10] + "."
    if stake > PLATFORM_MAX_ENTRY:
        return "platform_limit", "Mesa indisponível: entradas acima de R$ 1.000 exigem verificação reforçada de identidade, ainda não disponível."
    if stake > p.get("max_entry", 0):
        return "user_limit", "Esta entrada excede o limite por partida que você definiu."
    if loss + stake > p.get("daily_loss_limit", 0):
        return "loss_limit", "Esta entrada pode ultrapassar seu limite diário de perdas."
    if balance < stake:
        return "balance", "Saldo insuficiente. Faça um depósito na carteira para entrar."
    return None, None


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
        code, msg = paid_block_reason(p, stake, await wallet_balance(uid), await today_loss(uid), now())
        if code:
            raise HTTPException(403, {"code": code, "message": msg})
        if not await debit(uid, stake, "entry", match_id=mid, note=f"Entrada mesa {cfg['label']}"):
            raise HTTPException(403, {"code": "balance", "message": "Saldo insuficiente."})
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
    deposits = await db.payment_transactions.find({"user_id": uid}, {"_id": 0}).sort("created_at", -1).to_list(50)
    for d in deposits:
        d["created_at"] = d["created_at"].isoformat() if isinstance(d["created_at"], datetime) else d["created_at"]
        d.pop("updated_at", None)
    return {"matches": matches, "transactions": tx, "deposits": deposits}


# ---------- payments (Stripe claimable sandbox) ----------

class CheckoutIn(BaseModel):
    package_id: str
    origin_url: str


@api.get("/payments/packages")
async def packages():
    return {"packages": [{"id": k, "amount": v} for k, v in PACKAGES.items()], "daily_limit": DAILY_DEPOSIT_LIMIT}


async def credit_deposit(session_id):
    """Idempotent: flip pending→paid once, then credit wallet."""
    rec = await db.payment_transactions.find_one_and_update(
        {"session_id": session_id, "payment_status": {"$ne": "paid"}},
        {"$set": {"status": "completed", "payment_status": "paid", "updated_at": now()}})
    if rec:
        await credit(rec["user_id"], rec["amount"], "deposit", session_id=session_id, note="Depósito via Stripe")


@api.post("/payments/checkout")
async def checkout(body: CheckoutIn, p: dict = Depends(get_profile)):
    uid = p["user_id"]
    if body.package_id not in PACKAGES:
        raise HTTPException(400, "Pacote inválido")
    if not compliance_ok(p):
        raise HTTPException(403, "Confirme idade (18+) e residência no Brasil antes de depositar.")
    amount = PACKAGES[body.package_id]
    rows = await db.payment_transactions.find({"user_id": uid, "payment_status": "paid",
                                               "created_at": {"$gte": day_start()}}, {"amount": 1}).to_list(500)
    if sum(r["amount"] for r in rows) + amount > DAILY_DEPOSIT_LIMIT:
        raise HTTPException(403, "Limite diário de depósito (R$ 1.000) atingido.")
    lookup = f"truco_{body.package_id}"
    prices = stripe.Price.list(lookup_keys=[lookup], active=True, limit=1).data
    if not prices:
        raise HTTPException(500, "Pacote não configurado")
    kwargs = dict(line_items=[{"price": prices[0].id, "quantity": 1}], mode="payment",
                  success_url=f"{body.origin_url}/payment/success?session_id={{CHECKOUT_SESSION_ID}}",
                  cancel_url=f"{body.origin_url}/payment/cancel",
                  metadata={"user_id": uid, "package_id": body.package_id})
    session = stripe.checkout.Session.create(**kwargs)
    await db.payment_transactions.insert_one({
        "session_id": session.id, "user_id": uid, "package_id": body.package_id, "amount": amount,
        "currency": "brl", "status": "initiated", "payment_status": "pending",
        "created_at": now(), "updated_at": now()})
    return {"checkout_url": session.url, "session_id": session.id}


@api.get("/payments/status/{session_id}")
async def payment_status(session_id: str):
    rec = await db.payment_transactions.find_one({"session_id": session_id}, {"_id": 0})
    if not rec:
        raise HTTPException(404, "Transação não encontrada")
    if rec["payment_status"] not in ("paid", "refunded"):
        try:
            s = stripe.checkout.Session.retrieve(session_id)
            if s.payment_status == "paid":
                await db.payment_transactions.update_one({"session_id": session_id},
                                                         {"$set": {"stripe_payment_intent_id": s.payment_intent}})
                await credit_deposit(session_id)
            elif s.status == "expired":
                await db.payment_transactions.update_one({"session_id": session_id, "payment_status": "pending"},
                                                         {"$set": {"status": "expired", "payment_status": "expired"}})
        except stripe.error.StripeError:
            pass
        rec = await db.payment_transactions.find_one({"session_id": session_id}, {"_id": 0})
    return {"session_id": session_id, "status": rec["status"], "payment_status": rec["payment_status"]}


@api.post("/payments/refund/{session_id}")
async def refund_deposit(session_id: str, p: dict = Depends(get_profile)):
    uid = p["user_id"]
    rec = await db.payment_transactions.find_one({"session_id": session_id, "user_id": uid}, {"_id": 0})
    if not rec or rec["payment_status"] != "paid":
        raise HTTPException(404, "Depósito não elegível para reembolso")
    if not await debit(uid, rec["amount"], "deposit_refund", session_id=session_id, note="Reembolso de depósito"):
        raise HTTPException(403, "Saldo atual menor que o valor do depósito — reembolso indisponível.")
    try:
        pi = rec.get("stripe_payment_intent_id") or stripe.checkout.Session.retrieve(session_id).payment_intent
        stripe.Refund.create(payment_intent=pi)
    except stripe.error.StripeError as e:
        await credit(uid, rec["amount"], "deposit_refund_reverted", session_id=session_id, note="Falha no reembolso")
        raise HTTPException(502, f"Falha no reembolso: {e.user_message or 'tente novamente'}")
    await db.payment_transactions.update_one({"session_id": session_id},
                                             {"$set": {"status": "refunded", "payment_status": "refunded"}})
    return {"ok": True}


@app.post("/api/stripe/webhook")
async def stripe_webhook(request: Request):
    payload = await request.body()
    try:
        event = stripe.Webhook.construct_event(payload, request.headers.get("stripe-signature", ""),
                                               STRIPE_WEBHOOK_SECRET)
    except (stripe.error.SignatureVerificationError, ValueError):
        raise HTTPException(400, "Invalid signature")
    obj, t = event["data"]["object"], event["type"]
    if t in ("checkout.session.completed", "checkout.session.async_payment_succeeded") and \
            obj.get("payment_status") == "paid":
        await db.payment_transactions.update_one({"session_id": obj["id"]},
                                                 {"$set": {"stripe_payment_intent_id": obj.get("payment_intent")}})
        await credit_deposit(obj["id"])
    elif t == "checkout.session.async_payment_failed":
        await db.payment_transactions.update_one({"session_id": obj["id"]},
                                                 {"$set": {"status": "failed", "payment_status": "failed"}})
    elif t == "checkout.session.expired":
        await db.payment_transactions.update_one({"session_id": obj["id"], "payment_status": "pending"},
                                                 {"$set": {"status": "expired", "payment_status": "expired"}})
    return {"status": "ok"}


@api.get("/")
async def root():
    return {"message": "TrucoOnline Filler API", "rake": RAKE}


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
