"""Check the helper's proposed edits against the kitchen. Never mutate the input."""
from __future__ import annotations

from copy import deepcopy
from datetime import timedelta

from . import catalog as C, engine as E, pantry as P, store as S

KINDS = ("add_food", "remove_food", "people", "minutes", "diet", "allergy", "never", "suggest", "plan")
BLANK = {"id": "", "value": None, "days_left": None, "slot": ""}  # small models leave out or fill in fields that do not matter


def slots(doc, today):
    p = doc["plan"]
    return {key: f"{(today + timedelta(days=n)):%A} {C.MEALS[m].lower()}" for n in range(p["days"]) for m in p["meals"]
            if (key := f"{n}{m}") not in p["done"]}


def _integer(v, lo, hi):
    return type(v) in (int, float) and lo <= v <= hi and int(v) == v


def apply(doc, raw, today, book=None):
    out = deepcopy(doc)
    rules, shelf, plan = out["rules"], out["shelf"], out["plan"]
    book = S.book(doc) if book is None else book
    done, refused, suggestions, dishes = [], [], [], []

    def refuse(why):
        if why not in refused:
            refused.append(why)

    def protected():
        return f"Only you can change an existing diet or remove an allergy or never food. Use the For {rules['people']} button."

    actions = raw.get("actions") if isinstance(raw, dict) else None
    if not isinstance(actions, list) or len(actions) > 60:
        return out, [], ["The helper did not send a usable list of changes."], []
    rule_kinds = ("people", "minutes", "diet", "allergy", "never")
    for a in sorted(actions, key=lambda a: not isinstance(a, dict) or a.get("kind") not in rule_kinds):
        if isinstance(a, dict) and a.get("kind") == "loosen":
            refuse(protected())
            continue
        if isinstance(a, dict) and a.get("kind") == "too_much":
            refuse("It tried to rewrite the whole plan, so I left the plan alone. Ask again, or use the Tiffin page.")
            continue
        if isinstance(a, dict) and a.get("kind") == "unsure" and a.get("id") in C.ingredients():
            refuse(f"I was not sure the {C.get(a['id']).name} is gone, so it stays on the shelf.")
            continue
        if not isinstance(a, dict) or a.get("kind") not in KINDS:
            refuse("That change is not available. " + protected())
            continue
        kind, i, v, days, slot = ({**BLANK, **a}[k] for k in ("kind", "id", "value", "days_left", "slot"))
        if not isinstance(i, str):
            refuse("That change had unexpected details. " + protected())
        elif kind in ("suggest", "plan"):
            dishes.append((kind, i, slot))
        elif kind in ("people", "minutes"):
            key, lo, hi = ("people", 1, 12) if kind == "people" else ("max_minutes", 5, 60)
            if not _integer(v, lo, hi):
                refuse(f"Choose a whole number from {lo} to {hi} for {kind}.")
            elif rules[key] != v:
                rules[key] = int(v)
                done.append(f"Set the table for {int(v)}." if kind == "people" else f"Set the time limit to {int(v)} minutes.")
        elif kind == "diet":
            if i not in C.DIETS or rules["diet"] not in ("any", i):
                refuse(protected())
            elif rules["diet"] != i:
                rules["diet"] = i
                done.append(f"Set the diet to {C.DIETS[i][0].lower()}.")
        elif kind in ("allergy", "never"):
            key, names = ("avoid", C.ALLERGENS) if kind == "allergy" else ("never", C.ingredients())
            if i not in names:
                refuse("That restriction was not recognised. " + protected())
            elif i not in rules[key]:
                rules[key] = sorted([*rules[key], i])
                name = C.ALLERGENS[i].lower() if kind == "allergy" else C.get(i).name
                done.append(f"Added {name} to the {'allergy' if kind == 'allergy' else 'never'} list.")
        elif i not in C.ingredients():
            refuse("One of those foods is not in my larder.")
        elif kind == "remove_food":
            if i not in shelf:
                refuse(f"There is no {C.get(i).name} on the shelf.")
            elif type(v) in (int, float) and 0 < v < shelf[i]["g"]:
                shelf[i]["g"] -= v
                done.append(f"Took {C.amount(i, v)} of {C.get(i).name} off the shelf.")
            else:
                del shelf[i]
                done.append(f"Took {C.get(i).name} off the shelf.")
        else:
            old = shelf.get(i, {"g": 0, "by": None})
            if type(v) not in (int, float) or not 1 <= v <= 10000 or old["g"] + v > 50000:
                refuse("That weight is outside the shelf limits.")
            elif days not in (None, -1) and not _integer(days, 0, 60):
                refuse("Days left must be between 0 and 60.")
            else:
                by = P.shelf_life(i, today, int(days) if days not in (None, -1) else None)
                shelf[i] = {"g": old["g"] + v, "by": min(filter(None, (old["by"], by)), default=None)}
                done.append(f"Put {C.amount(i, v)} of {C.get(i).name} on the shelf.")

    if dishes:
        offered = {d["recipe"].id for d in E.ideas(doc["shelf"], S.rules(doc), today, book=book)}
        fit = {d["recipe"].id: d for d in E.ideas(shelf, S.rules(out), today, book=book)}
        available, pins = slots(out, today), {}
        for kind, i, slot in dishes:
            if i not in offered or i not in fit:
                refuse("One of the dishes it picked does not fit your rules, so I left it out.")
            elif kind == "suggest":
                if i not in suggestions:
                    suggestions.append(i)
            elif not isinstance(slot, str) or slot not in available or slot[1] not in book[i].meals:
                refuse("That dish does not fit the chosen meal or day.")
            else:
                pins[slot] = i
        if pins:
            checked = E.plan(shelf, S.rules(out), today, plan["days"], plan["meals"], fixed={**plan["fixed"], **pins},
                             ban=frozenset(plan["ban"]), done=frozenset(plan["done"]), book=book, seed=plan["seed"])
            for slot, i in pins.items():
                if slot not in checked["slots"] or checked["slots"][slot]["recipe"].id != i:
                    refuse(f"{book[i].name} will not work for {available[slot]}: too much of it is used up by then.")
                elif plan["fixed"].get(slot) != i:
                    plan["fixed"][slot], plan["start"] = i, today.isoformat()
                    done.append(f"Packed {book[i].name} for {available[slot]}.")
        if any(kind == "suggest" for kind, _, _ in dishes):
            gone = doc["shelf"].keys() - shelf.keys()  # do not answer "the eggs are gone" with "buy eggs"
            suggestions = sorted((fit[i] for i in dict.fromkeys([*suggestions, *fit])), key=lambda d: bool(gone & d["buys"].keys()))[:3]
    return out, done, refused, suggestions
