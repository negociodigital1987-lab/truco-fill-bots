"""Lobby tables and filler balancing by stake and time of day."""
import math
import random
from datetime import datetime, timedelta, timezone

from truco_engine import BOT_NAMES

SEATS = 4
# stake (cents) -> filler limit across all tables of that stake
# (pontos de entrada, rótulo, vale pontos?, máximo de jogadores automáticos na sala)
LIMITS = [(0, "Treino", False, 40), (10, "10 pts", True, 40), (50, "50 pts", True, 38), (100, "100 pts", True, 36),
          (250, "250 pts", True, 34), (500, "500 pts", True, 34), (1000, "1.000 pts", True, 34),
          (2500, "2.500 pts", True, 34), (5000, "5.000 pts", True, 34), (10000, "10.000 pts", True, 34),
          (50000, "50.000 pts", True, 20)]
STAKES = [{"stake": st, "label": lb, "paid": pd, "filler_limit": lim, "tables": math.ceil(lim / (SEATS - 1)) + 2}
          for st, lb, pd, lim in LIMITS]
STAKE_MAP = {s["stake"]: s for s in STAKES}
RAKE = 0.0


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
    occ = {t: min(len(real_by_table.get(t, [])), SEATS - 1) for t in tables}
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
    return [{"name": nm} for nm in rng.sample(BOT_NAMES, 3)[:count]]


def lobby(real_names, now=None):
    now = now or datetime.now(timezone.utc)
    out = []
    for cfg in STAKES:
        by_table = real_names.get(cfg["stake"], {})
        rows = []
        for table_id, real, fill in balance(cfg, by_table, now):
            players = [{"name": n} for n in by_table.get(table_id, [])[:real]] + filler_identities(table_id, fill, now)
            rows.append({"table_id": table_id, "online": len(players), "seats": SEATS,
                         "free_seats": SEATS - len(players), "players": players})
        out.append({"stake": cfg["stake"], "label": cfg["label"], "paid": cfg["paid"], "tables": cfg["tables"],
                    "prize": prize_for(cfg["stake"]), "tables_list": rows, "online": sum(r["online"] for r in rows)})
    return {"stakes": out}
