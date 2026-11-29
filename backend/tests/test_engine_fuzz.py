# Engine fuzz: random legal user actions over many matches must never crash and always reach 12 points
import random
import sys
sys.path.insert(0, "/app/backend")
import truco_engine as eng  # noqa: E402


def test_fuzz_engine():
    for seed in range(300):
        rng = random.Random(seed)
        mode = rng.choice(["paulista", "mineiro"])
        m = eng.new_match(mode, seed)
        steps = 0
        while m["status"] == "playing":
            steps += 1
            assert steps < 2000, f"seed {seed} stuck"
            v = eng.view(m)
            if v["must_respond"]:
                opts = ["accept", "refuse"] + (["raise"] if v["can_reraise"] else [])
                a = {"type": "respond", "answer": rng.choice(opts)}
            elif v["can_truco"] and rng.random() < 0.3:
                a = {"type": "truco"}
            elif v["can_play"]:
                a = {"type": "play", "index": rng.randrange(len(v["my_cards"]))}
            else:
                raise AssertionError(f"seed {seed}: no user action available, view={v}")
            eng.user_action(m, a, [], rng, "Você")
            assert all(0 <= s <= 12 for s in m["scores"])
            hv = m["hand"]["value"]
            assert hv in eng.MODES[mode]["ladder"]
        assert max(m["scores"]) == 12
