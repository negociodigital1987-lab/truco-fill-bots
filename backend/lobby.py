"""Lobby tables and filler balancing by stake and time of day."""
import math
import random
from datetime import datetime, timedelta, timezone

from truco_engine import BOT_NAMES, PROFILES

SEATS = 4
# stake (cents) -> filler limit across all tables of that stake
LIMITS = [(0, "Grátis", False, 40), (25, "R$ 0,25", True, 40), (100, "R$ 1", True, 38), (200, "R$ 2", True, 36),
          (500, "R$ 5", True, 34), (1000, "R$ 10", True, 34), (2500, "R$ 25", True, 34), (5000, "R$ 50", True, 34),
          (10000, "R$ 100", True, 34), (20000, "R$ 200", True, 34), (50000000, "R$ 500.000", True, 3)]
STAKES = [{"stake": st, "label": lb, "paid": pd, "filler_limit": lim, "tables": math.ceil(lim / (SEATS - 1)) + 2}
          for st, lb, pd, lim in LIMITS]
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
    return max(0.45, min(1.0, 0.5 + 0.5 * peak + jitter))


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
