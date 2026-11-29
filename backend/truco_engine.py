"""Truco Paulista/Mineiro rules and filler (bot) decision engine."""
import random

RANKS = ["4", "5", "6", "7", "Q", "J", "K", "A", "2", "3"]
SUITS = ["ouros", "espadas", "copas", "paus"]
MODES = {
    "paulista": {"ladder": [1, 3, 6, 9, 12]},
    "mineiro": {"ladder": [2, 4, 8, 10, 12]},
}
CALL_NAMES = ["TRUCO", "SEIS", "NOVE", "DOZE"]
MINEIRO_MANILHAS = {("4", "paus"): 13, ("7", "copas"): 12, ("A", "espadas"): 11, ("7", "ouros"): 10}
TARGET = 12

PROFILES = [
    {"key": "cauteloso", "label": "Cauteloso", "risk": 0.2, "bluff": 0.05, "chat": 0.35, "speed": [1000, 2000]},
    {"key": "equilibrado", "label": "Equilibrado", "risk": 0.5, "bluff": 0.15, "chat": 0.45, "speed": [750, 1600]},
    {"key": "agressivo", "label": "Agressivo", "risk": 0.8, "bluff": 0.3, "chat": 0.6, "speed": [550, 1200]},
    {"key": "blefador", "label": "Blefador", "risk": 0.6, "bluff": 0.5, "chat": 0.7, "speed": [650, 1500]},
]
BOT_NAMES = ["Tião", "Dona Cida", "Zeca", "Marquinho", "Bia", "Rogério", "Lurdinha", "Neno", "Juca", "Carol",
             "Pedrão", "Fafá", "Toninho", "Gabi", "Seu Lima", "Duda", "Quitéria", "Betão", "Nina", "Chicão",
             "Rafa_SP", "Ju Ribeiro", "MarcosBH", "Léo Truqueiro", "Paty", "Fernandinho", "Cláudio M.", "Vanessa",
             "Gui_zap", "Dani Costa", "Robson", "Tati", "Edu Mineiro", "Kaká", "Lu Andrade", "Serginho",
             "Bruno R.", "Aninha", "Joãozinho", "Celso", "Mari", "Thiago_RJ", "Neide", "Vitão", "Sandrinha"]

CHAT = {
    "call": ["TRUCO! Vem pro jogo!", "Truco, marreco!", "Vai encarar?", "Pede que eu dou!", "É agora!"],
    "accept": ["Desce!", "Cai dentro!", "Aceito, bora.", "Pode vir.", "Topo!"],
    "refuse": ["Corro dessa.", "Essa não, vai.", "Pode levar.", "Deixa pra próxima."],
    "raise": ["Aumenta!", "Toma mais essa!", "Quer mais? Toma!", "Dobra a aposta!"],
    "win_trick": ["Essa é nossa!", "Boa, parceiro!", "Tá na mão!", "Segura essa."],
    "lose_hand": ["Faz parte.", "Próxima é nossa.", "Bem jogado.", "Tá bom, tá bom..."],
    "win_hand": ["Ponto nosso!", "Isso aí!", "Valeu, parceiro.", "Mais um!"],
    "greet": ["Boa sorte a todos!", "Bora jogar!", "Fala, mesa!", "Bom jogo!"],
}


def card_power(card, mode, manilha):
    r, s = card["r"], card["s"]
    if mode == "mineiro":
        if (r, s) in MINEIRO_MANILHAS:
            return MINEIRO_MANILHAS[(r, s)]
    elif r == manilha:
        return 10 + SUITS.index(s)
    return RANKS.index(r)


def is_manilha(card, mode, manilha):
    return card_power(card, mode, manilha) >= 10


def new_deck(rng):
    deck = [{"r": r, "s": s} for r in RANKS for s in SUITS]
    rng.shuffle(deck)
    return deck


def make_bots(rng):
    names = rng.sample(BOT_NAMES, 3)
    return {str(seat): {**rng.choice(PROFILES), "name": names[i], "is_bot": True} for i, seat in enumerate([1, 2, 3])}


def deal_hand(m, rng, starter):
    deck = new_deck(rng)
    hands = [[deck.pop() for _ in range(3)] for _ in range(4)]
    vira = deck.pop() if m["mode"] == "paulista" else None
    manilha = RANKS[(RANKS.index(vira["r"]) + 1) % len(RANKS)] if vira else None
    ladder = MODES[m["mode"]]["ladder"]
    eleven = TARGET - 1 in m["scores"]
    m["hand"] = {
        "hands": hands, "vira": vira, "manilha": manilha, "trick": [], "tricks": [],
        "value": ladder[1] if eleven else ladder[0], "raise_lock": None, "pending": None,
        "turn": starter, "starter": starter, "eleven": eleven, "raise_checked": None,
        "trick_leader": starter,
    }
    m["hand_no"] = m.get("hand_no", 0) + 1


def new_match(mode, seed=None):
    rng = random.Random(seed)
    m = {"mode": mode, "scores": [0, 0], "status": "playing", "winner_team": None,
         "bots": make_bots(rng), "cards_played": 0, "hand_no": 0}
    deal_hand(m, rng, 0)
    return m


def next_value(m):
    ladder = MODES[m["mode"]]["ladder"]
    v = m["hand"]["value"]
    i = ladder.index(v) if v in ladder else 0
    return ladder[i + 1] if i + 1 < len(ladder) else None


def can_raise(m, team):
    h = m["hand"]
    return (m["status"] == "playing" and not h["pending"] and not h["eleven"]
            and h["raise_lock"] != team and next_value(m) is not None)


def call_name(m, value):
    ladder = MODES[m["mode"]]["ladder"]
    return CALL_NAMES[ladder.index(value) - 1]


def decide(t):
    if t.count(0) >= 2:
        return 0
    if t.count(1) >= 2:
        return 1
    if len(t) >= 2:
        if t[0] == -1 and t[1] != -1:
            return t[1]
        if t[0] != -1 and t[1] == -1:
            return t[0]
    if len(t) == 3:
        if t[2] != -1:
            return t[2]
        return t[0] if t[0] != -1 else (t[1] if t[1] != -1 else -1)
    return None


# ---------- public view / events ----------

def seat_name(m, seat, user_name):
    return user_name if seat == 0 else m["bots"][str(seat)]["name"]


def view(m, user_name="Você"):
    h = m["hand"]
    pend = h["pending"]
    players = []
    for seat in range(4):
        players.append({"seat": seat, "team": seat % 2, "name": seat_name(m, seat, user_name),
                        "cards_left": len(h["hands"][seat])})
    user_turn = m["status"] == "playing" and not pend and h["turn"] == 0
    return {
        "mode": m["mode"], "status": m["status"], "scores": m["scores"], "winner_team": m["winner_team"],
        "hand_no": m["hand_no"], "players": players,
        "my_cards": [{**c, "manilha": is_manilha(c, m["mode"], h["manilha"])} for c in h["hands"][0]],
        "vira": h["vira"], "manilha": h["manilha"], "value": h["value"], "eleven": h["eleven"],
        "trick": [{"seat": p["seat"], "card": {**p["card"], "manilha": is_manilha(p["card"], m["mode"], h["manilha"])}}
                  for p in h["trick"]],
        "tricks": h["tricks"], "turn": h["turn"],
        "pending": ({**pend, "name": call_name(m, pend["value"])} if pend else None),
        "can_play": user_turn,
        "can_truco": user_turn and can_raise(m, 0),
        "truco_label": call_name(m, next_value(m)) if next_value(m) else None,
        "must_respond": bool(pend and pend["by_team"] == 1),
        "can_reraise": bool(pend and pend["by_team"] == 1 and _ladder_after(m, pend["value"]) is not None),
        "cards_played": m["cards_played"],
    }


def _ladder_after(m, value):
    ladder = MODES[m["mode"]]["ladder"]
    i = ladder.index(value)
    return ladder[i + 1] if i + 1 < len(ladder) else None


def emit(m, events, kind, seat=None, text=None, delay=0, user_name="Você", **extra):
    events.append({"kind": kind, "seat": seat, "text": text, "delay": delay,
                   "view": view(m, user_name), **extra})


def bot_delay(m, seat, rng, extra=0):
    lo, hi = m["bots"][str(seat)]["speed"]
    return rng.randint(lo, hi) + extra


def maybe_chat(m, seat, kind, rng, force=False):
    bot = m["bots"].get(str(seat))
    if not bot:
        return None
    if force or rng.random() < bot["chat"]:
        return rng.choice(CHAT[kind])
    return None


# ---------- core transitions ----------

def play_card(m, seat, idx, events, rng, user_name, delay=0):
    h = m["hand"]
    card = h["hands"][seat].pop(idx)
    h["trick"].append({"seat": seat, "card": card, "power": card_power(card, m["mode"], h["manilha"])})
    m["cards_played"] += 1
    h["turn"] = (seat + 1) % 4
    emit(m, events, "play", seat, delay=delay, user_name=user_name)
    if len(h["trick"]) == 4:
        resolve_trick(m, events, rng, user_name)


def resolve_trick(m, events, rng, user_name):
    h = m["hand"]
    best = max(p["power"] for p in h["trick"])
    tops = [p for p in h["trick"] if p["power"] == best]
    teams = {p["seat"] % 2 for p in tops}
    winner = teams.pop() if len(teams) == 1 else -1
    h["tricks"].append(winner)
    lead_seat = tops[0]["seat"]
    text = None
    if winner == 1 or (winner == 0 and lead_seat == 2):
        text = maybe_chat(m, lead_seat if winner != -1 else 1, "win_trick", rng)
    emit(m, events, "trick_end", lead_seat if text else None, text=text, delay=900,
         user_name=user_name, trick_winner=winner)
    h["trick"] = []
    h["turn"] = lead_seat
    h["trick_leader"] = lead_seat
    h["raise_checked"] = None
    result = decide(h["tricks"])
    if result is not None:
        end_hand(m, result, events, rng, user_name, reason="tricks")


def end_hand(m, team, events, rng, user_name, reason, points=None):
    h = m["hand"]
    pts = points if points is not None else h["value"]
    if team in (0, 1):
        m["scores"][team] = min(TARGET, m["scores"][team] + pts)
    chat_seat = 1 if team == 0 else 3
    text = maybe_chat(m, chat_seat, "lose_hand" if team == 0 else "win_hand", rng)
    if m["scores"][0] >= TARGET or m["scores"][1] >= TARGET:
        m["status"] = "finished"
        m["winner_team"] = 0 if m["scores"][0] >= TARGET else 1
        emit(m, events, "match_end", chat_seat if text else None, text=text, delay=1000, user_name=user_name,
             hand_winner=team, points=pts, reason=reason)
        return
    emit(m, events, "hand_end", chat_seat if text else None, text=text, delay=1000, user_name=user_name,
         hand_winner=team, points=pts, reason=reason)
    deal_hand(m, rng, (h["starter"] + 1) % 4)
    emit(m, events, "deal", delay=1200, user_name=user_name)


def raise_bet(m, seat, events, rng, user_name, delay=0):
    h = m["hand"]
    team = seat % 2
    nv = next_value(m)
    h["pending"] = {"by_team": team, "by_seat": seat, "value": nv}
    text = maybe_chat(m, seat, "call", rng, force=seat != 0)
    emit(m, events, "call", seat, text=text, delay=delay, user_name=user_name, call=call_name(m, nv))


def respond(m, seat, answer, events, rng, user_name, delay=0):
    h = m["hand"]
    pend = h["pending"]
    if answer == "accept":
        h["value"] = pend["value"]
        h["raise_lock"] = pend["by_team"]
        h["pending"] = None
        emit(m, events, "accept", seat, text=maybe_chat(m, seat, "accept", rng, force=seat != 0),
             delay=delay, user_name=user_name)
    elif answer == "refuse":
        h["pending"] = None
        emit(m, events, "refuse", seat, text=maybe_chat(m, seat, "refuse", rng, force=seat != 0),
             delay=delay, user_name=user_name)
        end_hand(m, pend["by_team"], events, rng, user_name, reason="run", points=h["value"])
    else:  # re-raise: accepts current call and raises one step
        h["value"] = pend["value"]
        nv = _ladder_after(m, pend["value"])
        h["pending"] = {"by_team": seat % 2, "by_seat": seat, "value": nv}
        h["raise_lock"] = None
        emit(m, events, "call", seat, text=maybe_chat(m, seat, "raise", rng, force=seat != 0),
             delay=delay, user_name=user_name, call=call_name(m, nv))


# ---------- bot brain (only sees its own cards + public table) ----------

def hand_strength(m, seat):
    h = m["hand"]
    powers = sorted((card_power(c, m["mode"], h["manilha"]) for c in h["hands"][seat]), reverse=True)
    if not powers:
        return 0.3
    top = powers[:2]
    s = sum(top) / (13 * len(top))
    team = seat % 2
    s += 0.18 * h["tricks"].count(team) - 0.18 * h["tricks"].count(1 - team)
    if h["trick"]:
        best = max(h["trick"], key=lambda p: p["power"])
        if best["seat"] % 2 != team and powers[0] <= best["power"]:
            s -= 0.15
    return max(0.0, min(1.0, s))


def bot_should_raise(m, seat, rng):
    bot = m["bots"][str(seat)]
    s = hand_strength(m, seat)
    return s + bot["risk"] * 0.25 > 0.82 or rng.random() < bot["bluff"] * 0.12


def bot_answer(m, seat, rng):
    bot = m["bots"][str(seat)]
    s = hand_strength(m, seat)
    if s > 0.78 and _ladder_after(m, m["hand"]["pending"]["value"]) and rng.random() < bot["risk"]:
        return "raise"
    if s + bot["risk"] * 0.22 + (0.12 if rng.random() < bot["bluff"] else 0) > 0.5:
        return "accept"
    return "refuse"


def bot_pick(m, seat):
    h = m["hand"]
    mode, man = m["mode"], h["manilha"]
    cards = sorted(enumerate(h["hands"][seat]), key=lambda ic: card_power(ic[1], mode, man))
    team = seat % 2
    if not h["trick"]:
        if h["tricks"] and h["tricks"][-1] == team:
            return cards[0][0]
        return cards[-1][0] if len(cards) <= 2 else cards[len(cards) // 2][0]
    best = max(h["trick"], key=lambda p: p["power"])
    ties = [p for p in h["trick"] if p["power"] == best["power"]]
    partner_wins = all(p["seat"] % 2 == team for p in ties)
    if partner_wins:
        return cards[0][0]
    beating = [ic for ic in cards if card_power(ic[1], mode, man) > best["power"]]
    return beating[0][0] if beating else cards[0][0]


def advance(m, events, rng, user_name):
    while m["status"] == "playing":
        h = m["hand"]
        pend = h["pending"]
        if pend:
            resp_team = 1 - pend["by_team"]
            if resp_team == 0:
                return
            seat = max((1, 3), key=lambda s: hand_strength(m, s))
            respond(m, seat, bot_answer(m, seat, rng), events, rng, user_name, delay=bot_delay(m, seat, rng, 600))
            continue
        seat = h["turn"]
        if seat == 0:
            return
        key = f"{len(h['tricks'])}-{seat}"
        if h["raise_checked"] != key and can_raise(m, seat % 2):
            h["raise_checked"] = key
            if bot_should_raise(m, seat, rng):
                raise_bet(m, seat, events, rng, user_name, delay=bot_delay(m, seat, rng, 400))
                continue
        play_card(m, seat, bot_pick(m, seat), events, rng, user_name, delay=bot_delay(m, seat, rng))


def user_action(m, action, events, rng, user_name):
    h = m["hand"]
    kind = action.get("type")
    if m["status"] != "playing":
        raise ValueError("Partida encerrada")
    if kind == "play":
        if h["pending"] or h["turn"] != 0:
            raise ValueError("Não é sua vez")
        idx = action.get("index")
        if not isinstance(idx, int) or not 0 <= idx < len(h["hands"][0]):
            raise ValueError("Carta inválida")
        play_card(m, 0, idx, events, rng, user_name)
    elif kind == "truco":
        if h["turn"] != 0 or not can_raise(m, 0):
            raise ValueError("Não é possível pedir agora")
        raise_bet(m, 0, events, rng, user_name)
    elif kind == "respond":
        answer = action.get("answer")
        if not h["pending"] or h["pending"]["by_team"] != 1 or answer not in ("accept", "refuse", "raise"):
            raise ValueError("Nada para responder")
        if answer == "raise" and not _ladder_after(m, h["pending"]["value"]):
            raise ValueError("Não dá para aumentar mais")
        respond(m, 0, answer, events, rng, user_name)
    else:
        raise ValueError("Ação inválida")
    advance(m, events, rng, user_name)
