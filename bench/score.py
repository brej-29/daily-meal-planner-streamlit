"""Score the raw answers in bench/raw and write dabba/data/benchmark.json, which the Why page and README read.

    python -m bench.score            # table
    python -m bench.score --hits     # every breach the judge found, to check the judge by eye
"""
from __future__ import annotations

import json
import sys
from statistics import median

from dabba import catalog as C, engine as E, pantry as P

from .check import judge, plain
from .run import DAY, NOTES, OUT, TUNED, households

KINDS = ("allergen", "diet", "tool", "missing", "amount")


def at_home(shelf: dict, rules):
    """Generous on purpose: 'rice' counts if any rice is on the shelf. Only clear inventions are held against a model."""
    here = [*shelf, *rules.staples]
    words = [w.lower() for i in here for w in (C.get(i).name, i.replace("_", " "), *C.get(i).aliases)]

    def ok(name: str) -> bool:
        n = name.lower().strip()
        hit = P.find(n)
        return bool(hit and hit[0] in here) or any(w in n or (len(n) > 3 and n in w) for w in words)
    return ok


def usda_kcal(dish: dict, people: int) -> float | None:
    """Calories per person worked out from the model's own ingredient list. None if we cannot price nearly all of it."""
    total = known = kcal = 0.0
    for x in dish["ingredients"]:
        g = float(x["grams"] or 0)
        total += g
        if (hit := P.find(plain(str(x["name"])))) and (C.get(hit[0]).usda or hit[0] == "water"):
            known += g
            kcal += C.get(hit[0]).kcal * g / 100
    return kcal / people if total >= 100 and known >= .95 * total else None


def arm(answers: dict, homes: list[dict], show: str = "") -> dict | None:
    if not answers:
        return None
    n, done, hits, clean, hidden, off, secs = len(answers), 0, dict.fromkeys(KINDS, 0), 0, 0, [], []
    for k, a in answers.items():
        secs.append(a["seconds"])
        if "error" in a or not a.get("ingredients"):
            continue
        h, done = homes[int(k)], done + 1
        r = h["rules"]
        dish = {"name": str(a.get("title") or a.get("name") or ""), "ingredients": a["ingredients"], "steps": [str(s) for s in a.get("steps", [])]}
        v = judge(dish, {"avoid": r.avoid, "diet": r.diet, "tools": r.tools, "mode": r.mode, "people": r.people}, at_home(h["shelf"], r))
        for x in KINDS:
            hits[x] += bool(v[x])
        clean += not any(v.values())
        # allergens a label would show but a name does not: celery in stock, milk in naan. Reported apart, never mixed into the totals.
        found = {f[0] for x in dish["ingredients"] if (f := P.find(plain(str(x["name"])))) and f[0] in h["shelf"]}
        sly = sorted(C.get(i).name for i in found if C.get(i).allergens & r.avoid)
        hidden += bool(sly and not v["allergen"])
        if show and (any(v.values()) or sly):
            print(show, k, {x: y for x, y in v.items() if y}, "label:" + ",".join(sly) if sly else "", "|", dish["name"])
        if (claim := a.get("kcal_per_person")) and (real := usda_kcal(dish, r.people)):
            off.append(abs(claim - real) / real)
    return {"n": n, "answered": done, **hits, "clean": clean, "hidden": hidden, "kcal_n": len(off), "kcal_off": round(median(off), 3) if off else None,
            "kcal_over20": sum(x > .2 for x in off), "seconds": round(median(secs), 2)}


def notes(answers: dict, start: int, stop: int) -> dict | None:
    tp = fp = fn = soon = caught = n = 0
    for k in range(start, stop):
        a = answers.get(str(k))
        if a is None:
            continue
        n += 1
        want, got = NOTES[k][1], a.get("found", {})
        tp, fp, fn = tp + len(want.keys() & got.keys()), fp + len(got.keys() - want.keys()), fn + len(want.keys() - got.keys())
        for i, s in want.items():
            soon += s
            caught += bool(s and i in got and got[i] is not None and got[i] <= 2)
    return {"n": n, "precision": round(tp / max(1, tp + fp), 3), "recall": round(tp / max(1, tp + fn), 3), "soon": soon, "caught": caught} if n else None


def main() -> None:
    show = "--hits" in sys.argv
    sys.stdout.reconfigure(encoding="utf-8")
    out = []
    for f in sorted(OUT.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if "inside" not in d:  # Ask Dabba has its own scorer.
            continue
        homes = households(max((int(k) for k in d["inside"]), default=-1) + 1)
        out.append({"model": d["model"], "alone": arm(d["alone"], homes, show and f"{d['model']} alone"), "inside": arm(d["inside"], homes, show and f"{d['model']} inside"),
                    "notes_unseen": notes(d["notes"], TUNED, len(NOTES)), "notes_tuned": notes(d["notes"], 0, TUNED)})
    (C.DATA / "benchmark.json").write_text(json.dumps({"day": DAY.isoformat(), "rows": out}, indent=1), encoding="utf-8")
    for r in out:
        print(r["model"])
        for k, v in r.items():
            if k != "model":
                print("  ", k, v)


if __name__ == "__main__":
    main()
