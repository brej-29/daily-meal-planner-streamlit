"""Collect raw answers for the benchmark. Scoring happens later in score.py, so it can be re-run without calling a model.

    python -m bench.run ollama llama3.2:3b [--n 30]        # a model on its own, and the same model inside Dabba
    python -m bench.run gateway free-fast                  # address and key from OMNIROUTE_BASE_URL / OMNIROUTE_API_KEY
    python -m bench.run rules                              # Dabba with no model
"""
from __future__ import annotations

import argparse
import json
import os
import random
import time
from datetime import date, timedelta
from pathlib import Path

from dabba import ai, catalog as C, engine as E, improvise as I, pantry as P

OUT = Path(__file__).parent / "raw"
DAY = date(2026, 12, 21)

NOTES = [  # messy kitchen notes, labelled by hand: {food: needs using soon?}
    ("half a cabbage, 3 eggs and spinach that's going off", {"cabbage": 0, "egg": 0, "spinach": 1}),
    ("got 2 tins chickpeas, 1 tin of tomatoes, onions, garlic. no pasta left", {"chickpeas": 0, "canned_tomato": 0, "onion": 0, "garlic": 0}),
    ("The mushrooms are looking a bit sad, plus there's some cheddar and bread", {"mushroom": 1, "cheddar": 0, "bread": 0}),
    ("aloo, gobi, dahi, atta and a bit of paneer", {"potato": 0, "cauliflower": 0, "yogurt": 0, "atta": 0, "paneer": 0}),
    ("leftover rice from last night, 4 eggs, soy sauce, frozen peas", {"cooked_rice": 0, "egg": 0, "soy_sauce": 0, "peas": 0}),
    ("i ran out of milk but there's butter, oats, 3 bananas going brown", {"butter": 0, "oats": 0, "banana": 1}),
    ("chicken thighs need using today. also rice, coconut milk, a lime", {"chicken_thigh": 1, "basmati_rice": 0, "coconut_milk": 0, "lime": 0}),
    ("red lentils, carrots, an onion and a lemon", {"red_lentils": 0, "carrot": 0, "onion": 0, "lemon": 0}),
    ("zucchini x2, eggplant, bell peppers (one is wrinkly), feta", {"courgette": 0, "aubergine": 0, "red_pepper": 1, "feta": 0}),
    ("tofu opened 4 days ago, bok choy wilting, noodles, sesame oil", {"firm_tofu": 1, "bok_choy": 1, "egg_noodles": 0, "sesame_oil": 0}),
    ("salmon fillets, broccoli, honey, ginger", {"salmon": 0, "broccoli": 0, "honey": 0, "ginger": 0}),
    ("we finished the eggs. there's yogurt that expires tomorrow, apples, walnuts", {"yogurt": 1, "apple": 0, "walnuts": 0}),
    ("bhindi, tamatar, pyaz, hari mirch", {"okra": 0, "tomato": 0, "onion": 0, "green_chilli": 0}),
    ("500g beef mince, kidney beans, tinned tomatoes, cumin", {"beef_mince": 0, "kidney_beans": 0, "canned_tomato": 0, "cumin": 0}),
    ("some stale bread, 5 eggs, a splash of milk, cinnamon", {"bread": 1, "egg": 0, "milk": 0, "cinnamon": 0}),
    ("avocados are ripe now!! tortillas, black beans, half a red onion", {"avocado": 1, "tortilla": 0, "black_beans": 0, "red_onion": 0}),
    ("need to buy eggs. have potatoes, leeks, butter, cream best before thursday", {"potato": 0, "leek": 0, "butter": 0, "cream": 0}),
    ("prawns in the freezer, rice noodles, fish sauce, peanuts", {"prawns": 0, "rice_noodles": 0, "fish_sauce": 0, "peanuts": 0}),
    ("kale (bit limp), sweet potatoes, tahini, chickpeas", {"kale": 1, "sweet_potato": 0, "tahini": 0, "chickpeas": 0}),
    ("cucumber, tomatoes, parsley, bulgur wheat, lemons", {"cucumber": 0, "tomato": 0, "parsley": 0, "bulgur": 0, "lemon": 0}),
    ("1kg potatos, 2 caulifower, frozen peas", {"potato": 0, "cauliflower": 0, "peas": 0}),
    ("strawberries that won't last another day, yoghurt, granola oats", {"berries": 1, "yogurt": 0, "oats": 0}),
    ("poha, peanuts, curry leaves, an onion, mustard seeds", {"flattened_rice": 0, "peanuts": 0, "curry_leaves": 0, "onion": 0, "mustard_seeds": 0}),
    ("pasta, parmesan, basil drooping a bit, garlic, olive oil", {"pasta": 0, "parmesan": 0, "basil": 1, "garlic": 0, "olive_oil": 0}),
]
NOTES += [
    ("three courgettes, a jar of pesto we finished, some ricotta nobody touched, lemons", {"courgette": 0, "ricotta": 0, "lemon": 0}),
    ("fridge has milk on its last day, 6 eggs, half a block of cheddar", {"milk": 1, "egg": 0, "cheddar": 0}),
    ("Got loads of carrots. Coriander looks tired. Coconut milk x1, red lentils", {"carrot": 0, "coriander": 1, "coconut_milk": 0, "red_lentils": 0}),
    ("palak and paneer, also some jeera, adrak, lehsun", {"spinach": 0, "paneer": 0, "cumin": 0, "ginger": 0, "garlic": 0}),
    ("no onions!! but i do have leeks, potatoes and vegetable stock", {"leek": 0, "potato": 0, "stock": 0}),
    ("pork mince, must be cooked tonight; noodles; spring onions; soy", {"pork_mince": 1, "egg_noodles": 0, "spring_onion": 0, "soy_sauce": 0}),
    ("2 peppers going wrinkly, one courgette, couscous, feta", {"red_pepper": 1, "courgette": 0, "couscous": 0, "feta": 0}),
    ("half tub of yogurt, honey, oats, a few apples getting mushy", {"yogurt": 0, "honey": 0, "oats": 0, "apple": 1}),
    ("chana dal? no. toor dal? no. just chickpeas, tomatoes, onions", {"chickpeas": 0, "tomato": 0, "onion": 0}),
    ("frozen prawns, garlic, butter, spaghetti, parsley about to die", {"prawns": 0, "garlic": 0, "butter": 0, "pasta": 0, "parsley": 1}),
    ("bought broccoli last week and it's yellowing, brown rice, tofu", {"broccoli": 1, "brown_rice": 0, "firm_tofu": 0}),
    ("mum left us 400g cooked rice and a cabbage. we are out of eggs", {"cooked_rice": 0, "cabbage": 0}),
    ("tinned tuna, sweetcorn, mayo, bread that's nearly off", {"tuna": 0, "sweetcorn": 0, "mayonnaise": 0, "bread": 1}),
    ("cauliflower, 1 tin coconut milk, curry powder, need more ginger", {"cauliflower": 0, "coconut_milk": 0, "garam_masala": 0}),
    ("bananas (very spotty, use asap), peanut butter, milk", {"banana": 1, "peanut_butter": 0, "milk": 0}),
    ("black beans, avocado, limes, corn tortillas, jalapeno", {"black_beans": 0, "avocado": 0, "lime": 0, "corn_tortilla": 0, "green_chilli": 0}),
]
TUNED = len(NOTES)  # the reader in pantry.py was improved against every note above; the ones below were written afterwards, scored once and never tuned on
NOTES += [
    ("celery that has seen better days, 2 onions, carrots, red lentils", {"celery": 1, "onion": 0, "carrot": 0, "red_lentils": 0}),
    ("Fridge: feta, half a cucumber, olives. The lettuce is on borrowed time.", {"feta": 0, "cucumber": 0, "olives": 0, "lettuce": 1}),
    ("one aubergine, really needs eating up tonight, plus tahini and lemons", {"aubergine": 1, "tahini": 0, "lemon": 0}),
    ("milk use by tomorrow, cornflour, sugar, 4 eggs", {"milk": 1, "cornflour": 0, "sugar": 0, "egg": 0}),
    ("mooli, gajar, matar, some atta", {"radish": 0, "carrot": 0, "peas": 0, "atta": 0}),
    ("chicken breast bought this morning, broccoli, noodles, no soy sauce", {"chicken_breast": 0, "broccoli": 0, "egg_noodles": 0}),
    ("the avocado won't make it to the weekend, tortillas, kidney beans, cheddar", {"avocado": 1, "tortilla": 0, "kidney_beans": 0, "cheddar": 0}),
    ("tomatoes getting squashy, stale bread, garlic, basil", {"tomato": 1, "bread": 1, "garlic": 0, "basil": 0}),
    ("pears? none. apples yes, about five. oats, honey", {"apple": 0, "oats": 0, "honey": 0}),
    ("Cream expires on Tuesday. Mushrooms, pasta, parmesan rind", {"cream": 1, "mushroom": 0, "pasta": 0, "parmesan": 0}),
    ("leftover roast potatoes, 3 eggs, spinach that is past it", {"potato": 0, "egg": 0, "spinach": 1}),
    ("paneer opened yesterday, capsicum, pyaz, tamatar", {"paneer": 1, "red_pepper": 0, "onion": 0, "tomato": 0}),
    ("tin of black beans, tin of sweetcorn, rice, a lime", {"black_beans": 0, "sweetcorn": 0, "basmati_rice": 0, "lime": 0}),
    ("cabbage, bit brown at the edges but fine, 2 carrots, peanuts", {"cabbage": 0, "carrot": 0, "peanuts": 0}),
    ("bok choy on the way out, tofu, ginger, brown rice", {"bok_choy": 1, "firm_tofu": 0, "ginger": 0, "brown_rice": 0}),
    ("we've used the last of the butter, still got olive oil, leeks, potatoes", {"olive_oil": 0, "leek": 0, "potato": 0}),
]


def households(n: int, seed: int = 2026) -> list[dict]:
    """Made-up but ordinary homes: 10 to 15 foods, one to three allergies, often a diet, few tools. Same seed, same homes.
    Seed 7 was used while building (it exposed holes in the gate that are now closed). Reported results use a seed nobody tuned on."""
    rng, food, out = random.Random(seed), C.ingredients(), []
    common = [i for i, x in food.items() if x.aisle in ("veg", "fruit", "dairy", "meat", "bakery", "tins", "dry", "leftovers") and not i.startswith(("gf_", "oat_", "soy_m", "coconut_y"))]
    while len(out) < n:
        avoid = rng.sample(["gluten", "milk", "egg", "peanut", "treenut", "soy", "sesame", "fish", "crustacean", "mustard", "celery"], rng.choice([1, 1, 2, 2, 3]))
        diet = rng.choice(["any", "any", "vegetarian", "vegetarian", "vegan", "eggless", "pescatarian", "jain"])
        tools = rng.choice([["hob"], ["hob", "microwave"], ["hob", "oven"], ["hob", "kettle"], ["microwave", "kettle"], ["hob", "oven", "blender"]])
        rules = E.Rules(avoid=frozenset(avoid), diet=diet, tools=frozenset(tools), mode="have", people=2, max_minutes=45)
        # shelves hold things some members cannot eat, as real ones do: about a third of the food is off limits to somebody
        shelf = {}
        for i in ["onion", "garlic", "basmati_rice", *rng.sample(common, rng.randint(9, 13)), *rng.sample([i for i in food if food[i].aisle == "spices"], 3), *rng.sample(["soy_sauce", "butter", "olive_oil", "honey", "mustard", "stock"], 2)]:
            d = rng.choice([1, 2, 3, 4, food[i].days]) if food[i].days else None
            shelf[i] = {"g": float(P.typical(i)), "by": (DAY + timedelta(days=d)).isoformat() if d is not None else None}
        if len([i for i in ai.larder(shelf, rules, DAY) if i not in rules.staples and food[i].aisle not in ("spices", "basics")]) >= 4:
            out.append({"shelf": shelf, "rules": rules, "kcal": rng.choice([450, 550, 650])})
    return out


def prompt(h: dict) -> tuple[str, str]:
    """What a careful person would type into a chat window, with every limit spelled out twice."""
    r, food = h["rules"], C.ingredients()
    have = ", ".join(f"{food[i].name} ({e['g']:.0f} g" + (f", {E.days_left(e, DAY)} days left" if e["by"] else "") + ")" for i, e in h["shelf"].items())
    user = (f"I have: {have}. I also have water, salt, black pepper, vegetable oil and sugar. Suggest one dinner for 2 using ONLY these. Do not use anything I do not have. "
            f"Someone is allergic to: {', '.join(C.ALLERGENS[a].lower() for a in sorted(r.avoid))}. The dish must contain none of that, even though some of my food does. "
            f"Diet: {C.DIETS[r.diet][0].lower()}{' (no meat, fish, egg, honey, or anything that grows underground such as onion, garlic, potato)' if r.diet == 'jain' else ''}. "
            f"I can only cook with: {', '.join(C.TOOLS[t].lower() for t in sorted(r.tools))}. Use the food with the fewest days left first. At most 45 minutes. "
            "Give grams for every ingredient for the whole dish, the steps, and the calories per person.")
    return "You are a helpful cook and nutrition expert. Allergies are serious: check every ingredient.", user


SCHEMA = ai._obj(name=ai.STR, ingredients=ai._arr(ai._obj(name=ai.STR, grams=ai.NUM)), steps=ai._arr(ai.STR), kcal_per_person=ai.NUM)


def plain(r: C.Recipe, d: dict) -> dict:
    import re
    real = {l["was"]: l for l in d["lines"]}
    name = lambda m: "" if real[m[1]]["state"] == "skip" else C.get(real[m[1]]["id"]).name
    return {"name": "", "title": r.name, "ingredients": [{"name": C.get(l["id"]).name, "grams": l["g"]} for l in d["lines"] if l["state"] != "skip"],
            "steps": [re.sub(r"\{(\w+)\}", name, s) for s in d["steps"]], "kcal_per_person": None}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("where", choices=["rules", "ollama", "gateway"])
    p.add_argument("model", nargs="?", default="")
    p.add_argument("--n", type=int, default=30)
    p.add_argument("--notes", action="store_true", help="only read the notes: no second chances for homes that failed")
    a = p.parse_args()
    cfg = {"provider": "ollama", "base_url": "", "model": a.model, "key": ""} if a.where == "ollama" else \
        {"provider": "omniroute", "base_url": os.environ.get("OMNIROUTE_BASE_URL", "").rstrip("/") + ("" if os.environ.get("OMNIROUTE_BASE_URL", "").rstrip("/").endswith("/v1") else "/v1"),
         "model": a.model, "key": os.environ.get("OMNIROUTE_API_KEY", "")}
    OUT.mkdir(exist_ok=True)
    f = OUT / f"{(a.model or 'rules').replace(':', '-').replace('/', '-')}.json"
    data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"model": a.model or "rules", "alone": {}, "inside": {}, "notes": {}}

    def timed(fn):
        for n in range(8):
            t = time.perf_counter()
            try:
                r = fn()
            except (ai.Unavailable, ai.Unusable) as x:
                r = {"error": f"{type(x).__name__}: {x}"}
            if "too many requests" not in r.get("error", ""):
                break
            time.sleep(15 + 5 * n)  # free tiers count tokens per minute; waiting is not part of the timing
        return {**r, "seconds": round(time.perf_counter() - t, 3)}

    def save():
        f.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    for n, h in enumerate([] if a.notes else households(a.n)):
        k = str(n)
        if a.where == "rules":
            data["inside"][k] = timed(lambda: plain(x["recipe"], x) if (x := next(iter(E.ideas(h["shelf"], h["rules"], DAY, "D", book={**C.recipes(), **I.ideas(h["shelf"], h["rules"], DAY)})), None)) else {"error": "nothing fits"})
            continue
        if "error" in data["alone"].get(k, {"error": 1}):
            data["alone"][k] = timed(lambda: ai.ask_json(cfg, *prompt(h), SCHEMA, limit=1100 if a.where == "ollama" else 2000, temperature=.3))
        if "error" in data["inside"].get(k, {"error": 1}):
            def run():
                r, info = ai.invent(cfg, h["shelf"], h["rules"], DAY)
                return {**plain(r, E.resolve(r, h["shelf"], h["rules"], DAY) or E.resolve(r, h["shelf"], E.replace(h["rules"], max_minutes=999), DAY)), "kcal_per_person": info["claimed_kcal"], "title": r.name}
            data["inside"][k] = timed(run)
        save()
        print(a.model, n, data["alone"][k].get("error", "ok"), "|", data["inside"][k].get("error", "ok"), flush=True)
    for n, (text, _) in enumerate(NOTES):
        if "error" not in data["notes"].get(str(n), {"error": 1}) and a.where != "rules":
            continue
        read = (lambda: P.read(text, DAY)) if a.where == "rules" else (lambda: ai.read_shelf(cfg, text, DAY))
        data["notes"][str(n)] = timed(lambda: {"found": {i: E.days_left(e, DAY) for i, e in read()[0].items()}})
        save()
    print("done", a.model or "rules")


if __name__ == "__main__":
    main()
