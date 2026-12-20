"""Does planning around use-by dates save food? Same homes, same cookbook, same rules, five days of breakfasts and dinners, two cooks.

    python -m bench.impact

* Dabba: plans meals around what is about to turn.
* Fancy: every evening picks at random from all dishes it could make, as people who do not check the fridge do.

Both may improvise and may buy up to three things per dish. A simulation: it says what the plan makes possible, not what people do.
"""
from __future__ import annotations

import json
import random
from datetime import timedelta
from statistics import mean

from dabba import catalog as C, engine as E, improvise as I

from .run import DAY, households

DAYS, HOMES, SEED, MEALS = 5, 100, 5150, ("B", "D")


def fair(shelf: dict, rules: E.Rules) -> dict:
    """Drop food nobody here may eat, since no cook could save it, and only let food that really is short-lived be close to its date."""
    out = {}
    for i, e in shelf.items():
        if E.allowed(i, rules):
            life = C.get(i).days
            sealed = C.get(i).aisle == "tins"
            out[i] = {**e, "by": None} if sealed else {**e, "by": (DAY + timedelta(days=life)).isoformat()} if life > 14 else e
    return out


def fancy(shelf: dict, rules: E.Rules, rng: random.Random, book: dict) -> dict:
    left, slots, seen = shelf, {}, set()
    for n in range(DAYS):
        on = DAY + timedelta(days=n)
        for m in MEALS:
            can = [d for d in E.ideas(left, rules, on, m, book) if d["recipe"].id not in seen]
            if can:
                d = rng.choice(can)
                seen.add(d["recipe"].id)
                slots[f"{n}{m}"], left = d, E.take(left, d, on)
    return {"slots": slots, "left": left, "shopping": E.shopping(slots), "at_risk": E.at_risk(shelf, DAY + timedelta(days=DAYS)), "spoils": E.at_risk(left, DAY + timedelta(days=DAYS))}


def measure(p: dict) -> dict:
    risk = sum(p["at_risk"].values())
    lost = sum(min(g, p["at_risk"][i]) for i, g in p["spoils"].items() if i in p["at_risk"])
    return {"risk": risk, "lost": lost, "bought": len(p["shopping"]), "meals": len(p["slots"])}


def main() -> None:
    out = {"dabba": [], "fancy": []}
    for n, h in enumerate(households(HOMES, SEED)):
        rules = E.replace(h["rules"], mode="few", max_minutes=60)
        h["shelf"] = fair(h["shelf"], rules)
        book = {**C.recipes(), **I.ideas(h["shelf"], rules, DAY)}
        out["dabba"].append(measure(E.plan(h["shelf"], rules, DAY, DAYS, MEALS, book=book)))
        for t in range(5):  # five different moods per home, so one lucky draw does not decide it
            out["fancy"].append(measure(fancy(h["shelf"], rules, random.Random(n * 10 + t), book)))
    res = {"homes": HOMES, "days": DAYS}
    for k, rows in out.items():
        res[k] = {"at_risk": round(mean(r["risk"] for r in rows)), "lost": round(mean(r["lost"] for r in rows)), "bought": round(mean(r["bought"] for r in rows), 1),
                  "meals": round(mean(r["meals"] for r in rows), 1), "saved_share": round(1 - sum(r["lost"] for r in rows) / sum(r["risk"] for r in rows), 3)}
    res["coverage"] = coverage()
    (C.DATA / "impact.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


def coverage() -> dict:
    """Cooking only from the shelf, how many homes get at least one dinner: cookbook alone, and with improvising."""
    homes = [h for s in (1, 2, 3, 4, 5) for h in households(30, s)]
    book = sum(bool(E.ideas(h["shelf"], h["rules"], DAY)) for h in homes)
    both = sum(bool(E.ideas(h["shelf"], h["rules"], DAY, book={**C.recipes(), **I.ideas(h["shelf"], h["rules"], DAY)})) for h in homes)
    return {"homes": len(homes), "cookbook": book, "with_improvising": both}


if __name__ == "__main__":
    main()
