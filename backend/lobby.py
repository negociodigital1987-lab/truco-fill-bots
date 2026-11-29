"""Lobby tables and filler balancing by stake and time of day."""
import math
import random
from datetime import datetime, timedelta, timezone

from truco_engine import BOT_NAMES, PROFILES

SEATS = 4
# stake (cents) -> filler limit across all tables of that stake
STAKES = [
    {"stake": 0, "label": "Grátis", "paid": False, "filler_limit": 14, "tables": 5},
    {"stake": 25, "label": "R$ 0,25", "paid": True, "filler_limit": 12, "tables": 5},
    {"stake": 100, "label": "R$ 1", "paid": True, "filler_limit": 11, "tables": 5},
    {"stake": 200, "label": "R$ 2", "paid": True, "filler_limit": 10, "tables": 4},
    {"stake": 500, "label": "R$ 5", "paid": True, "filler_limit": 9, "tables": 4},
    {"stake": 1000, "label": "R$ 10", "paid": True, "filler_limit": 8, "tables": 4},
    {"stake": 2500, "label": "R$ 25", "paid": True, "filler_limit": 6, "tables": 3},
    {"stake": 5000, "label": "R$ 50", "paid": True, "filler_limit": 5, "tables": 3},
    {"stake": 10000, "label": "R$ 100", "paid": True, "filler_limit": 4, "tables": 2},
    {"stake": 20000, "label": "R$ 200", "paid": True, "filler_limit": 3, "tables": 2},
    {"stake": 50000000, "label": "R$ 500.000", "paid": True, "filler_limit": 1, "tables": 1},
]
STAKE_MAP = {s["stake"]: s for s in STAKES}
RAKE = 0.10


def prize_for(stake):
    return int(round(stake * 2 * (1 - RAKE)))


def day_factor(now):
    local = now - timedelta(hours=3)  # America/Sao_Paulo
    h = local.hour + local.minute / 60
    peak = (1 + math.cos(2 * math.pi * (h - 21) / 24)) / 2
    slot = int(now.timestamp() // 600)
    jitter = random.Random(slot).uniform(-0.08, 0.08)
    return max(0.2, min(1.0, 0.3 + 0.7 * peak + jitter))


def balance(stake_cfg, real_by_table, now):
    """Spread fillers: least-populated table first, cap by limit, keep one seat free per table."""
    n = stake_cfg["tables"]
    tables = [f"{stake_cfg['stake']}-t{i + 1}" for i in range(n)]
    occ = {t: min(real_by_table.get(t, 0), SEATS) for t in tables}
    fillers = {t: 0 for t in tables}
    target = round(stake_cfg["filler_limit"] * day_factor(now))
    rng = random.Random(f"{stake_cfg['stake']}-{int(now.timestamp() // 600)}")
    order = tables[:]
    rng.shuffle(order)
    for _ in range(target):
        open_t = [t for t in order if occ[t] + fillers[t] < SEATS - 1]
        if not open_t:
            break
        t = min(open_t, key=lambda x: occ[x] + fillers[x])
        fillers[t] += 1
    return [(t, occ[t], fillers[t]) for t in tables]


def filler_identities(table_id, count, now):
    rng = random.Random(f"{table_id}-{int(now.timestamp() // 600)}")
    names = rng.sample(BOT_NAMES, count)
    return [{"name": nm, "profile": rng.choice(PROFILES)["label"], "is_bot": True} for nm in names]


def lobby(real_counts, now=None):
    now = now or datetime.now(timezone.utc)
    out = []
    for cfg in STAKES:
        rows = []
        for table_id, real, fill in balance(cfg, real_counts.get(cfg["stake"], {}), now):
            rows.append({"table_id": table_id, "real_players": real, "fillers": fill,
                         "seats": SEATS, "free_seats": SEATS - real - fill,
                         "bots": filler_identities(table_id, fill, now)})
        out.append({**cfg, "prize": prize_for(cfg["stake"]), "rake_pct": int(RAKE * 100),
                    "tables_list": rows,
                    "total_real": sum(r["real_players"] for r in rows),
                    "total_fillers": sum(r["fillers"] for r in rows)})
    return {"day_factor": round(day_factor(now), 2), "stakes": out}
