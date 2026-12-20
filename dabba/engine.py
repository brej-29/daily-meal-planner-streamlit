"""The rules that decide what can be cooked, safely, with this shelf. No model is involved anywhere in this file.

Vocabulary
  shelf   {ingredient id: {"g": grams, "by": ISO date or None}}   what is at home
  rules   who is eating and what is allowed (see ``Rules``)
  dish    one recipe resolved against the shelf and the rules: what is used, swapped, skipped and bought
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field, replace
from datetime import date, timedelta

from . import catalog as C

MODES = {"have": ("Only what I have", 0), "few": ("Buy a few bits", 3), "shop": ("Happy to shop", 99)}
# weight of the stand-in for one gram of the original, where it is not one to one
RATIO = {("garlic", "garlic_powder"): .25, ("ginger", "ground_ginger"): .2, ("basil", "oregano"): .15, ("oregano", "thyme"): .7,
         ("green_chilli", "chilli_flakes"): .12, ("honey", "sugar"): .8, ("lemon", "cider_vinegar"): .6, ("lime", "cider_vinegar"): .6,
         ("onion", "spring_onion"): .7, ("parmesan", "nutritional_yeast"): .4, ("stock", "water"): 1.0, ("tomato_paste", "canned_tomato"): 3.0,
         ("bread", "gf_bread"): 1.0, ("canned_tomato", "tomato"): 1.0, ("yogurt", "coconut_yogurt"): 1.0}
ENOUGH = 0.5  # having at least half of what a dish asks for counts as having it; the rest is cooked a little lighter


@dataclass(frozen=True)
class Rules:
    avoid: frozenset = frozenset()  # allergens
    diet: str = "any"
    never: frozenset = frozenset()  # ingredient ids somebody dislikes
    tools: frozenset = frozenset({"hob", "oven", "microwave", "kettle"})
    max_level: int = 2
    max_minutes: int = 60
    cuisines: frozenset = frozenset()  # empty = all
    mode: str = "few"
    people: int = 2
    kcal: int = 0  # per person per day; 0 = cook the recipe as written
    staples: frozenset = field(default_factory=lambda: frozenset(C.STAPLES))


def allowed(i: str, rules: Rules) -> bool:
    ing = C.get(i)
    _, kinds, ids = C.DIETS[rules.diet]
    return not (ing.allergens & rules.avoid or ing.kinds & kinds or i in ids or i in rules.never)


def why_not(i: str, rules: Rules) -> str:
    """Plain reason an ingredient is off the table, '' if it is fine."""
    ing = C.get(i)
    hit = sorted(ing.allergens & rules.avoid)
    if hit:
        return "contains " + ", ".join(C.ALLERGENS[a].lower() for a in hit)
    _, kinds, ids = C.DIETS[rules.diet]
    if ing.kinds & kinds or i in ids:
        return f"not {C.DIETS[rules.diet][0].lower()}" if not rules.diet.startswith("no_") else C.DIETS[rules.diet][0].lower()
    return "on your never list" if i in rules.never else ""


def days_left(entry: dict, on: date) -> int | None:
    return None if not entry.get("by") else (date.fromisoformat(entry["by"]) - on).days


def urgency(days: int | None) -> float:
    """How much we want to cook this now: 1 today, fading to nothing in about a week. Past its date we do not count on it."""
    if days is None or days < 0:
        return 0.0
    return {0: 1.0, 1: .95, 2: .75, 3: .55, 4: .4, 5: .3, 6: .2, 7: .15}.get(days, .04)


def grams_at_home(i: str, shelf: dict, rules: Rules, on: date) -> float:
    if i in rules.staples:
        return math.inf
    e = shelf.get(i)
    if not e or (d := days_left(e, on)) is not None and d < 0:
        return 0.0
    return e["g"]


def _stand_ins(i: str, deep: bool):
    """Swaps for an ingredient, best first. ``deep`` also tries the swaps' own swaps, used when the original is unsafe."""
    first = C.get(i).swaps
    yield from first
    if deep:
        seen = {i, *first}
        for s in first:
            for t in C.get(s).swaps:
                if t not in seen:
                    seen.add(t)
                    yield t


def _seasoning(l: C.Line) -> bool:
    """Small enough that a dish still works without it, when the shop is not an option."""
    ing = C.get(l.id)
    return not l.essential and (ing.aisle == "spices" or l.g <= 20 and ing.aisle in ("basics", "veg", "dry", "fruit"))


def tool_fit(r: C.Recipe, rules: Rules) -> frozenset | None:
    return next((t for t in r.tools if t <= rules.tools), None)


def steps_for(r: C.Recipe, tools: frozenset) -> tuple[str, ...]:
    """A step written ``[oven] Roast it`` is only shown to a kitchen that cooks this dish in the oven."""
    out = []
    for s in r.steps:
        need, _, rest = s[1:].partition("] ") if s.startswith("[") else ("", "", s)
        if not need or need in tools:
            out.append(rest)
    return tuple(out)


def resolve(r: C.Recipe, shelf: dict, rules: Rules, on: date, scale: float = 1.0, max_buys: int | None = None) -> dict | None:
    """Fit one recipe to this kitchen. None if it cannot be made safely, with these tools, within these limits."""
    tools = tool_fit(r, rules)
    if tools is None or r.level > rules.max_level or r.total > rules.max_minutes:
        return None
    if rules.cuisines and r.cuisine not in rules.cuisines:
        return None
    k = rules.people / 2 * scale
    can_buy = rules.mode != "have"
    taken = {l.id for l in r.lines}
    used_now: dict[str, float] = {}
    lines, buys, gaps = [], {}, 0
    for l in r.lines:
        need, safe = l.g * k, allowed(l.id, rules)
        if l.essential and not safe:
            return None

        def stocked(i: str, want: float) -> bool:
            return grams_at_home(i, shelf, rules, on) - used_now.get(i, 0) >= want * ENOUGH

        pick, want, bought = None, need, False
        if safe and stocked(l.id, need):
            pick = l.id
        else:
            options = [] if l.essential else [
                (s, need * RATIO.get((l.id, s), 1.0)) for s in _stand_ins(l.id, deep=not safe) if s not in taken and allowed(s, rules)]
            at_home = next(((s, w) for s, w in options if stocked(s, w)), None)
            if at_home and not (l.optional and safe and can_buy and rules.mode == "shop"):
                pick, want = at_home
            elif l.optional and rules.mode != "shop":
                pass  # leave it out rather than send anyone to the shop for a garnish
            elif can_buy and safe:
                pick, bought = l.id, True
            elif can_buy and options:
                (pick, want), bought = options[0], True
        if pick is None:
            if not l.optional:
                if l.essential or not safe or can_buy:
                    return None
                gaps += not _seasoning(l)
                if gaps > 1:  # cooking only from the shelf, a dish may go without one real ingredient, never two
                    return None
            lines.append({"id": l.id, "was": l.id, "g": 0.0, "state": "skip", "why": why_not(l.id, rules) or "not at home"})
            continue
        taken.add(pick)
        home = grams_at_home(pick, shelf, rules, on) - used_now.get(pick, 0)
        g = want if bought else min(want, home)
        if bought:
            buys[pick] = buys.get(pick, 0) + g
        elif pick not in rules.staples:
            used_now[pick] = used_now.get(pick, 0) + g
        why = "" if pick == l.id else (why_not(l.id, rules) or "not at home")
        lines.append({"id": pick, "was": l.id, "g": g, "state": "buy" if bought else "home", "why": why})
    if len(buys) > (MODES[rules.mode][1] if max_buys is None else max_buys):
        return None
    rescue = sum(g * urgency(days_left(shelf[i], on)) for i, g in used_now.items())
    return {"recipe": r, "lines": lines, "buys": buys, "gaps": gaps, "uses": used_now, "rescue": rescue, "tools": tools,
            "steps": steps_for(r, tools), "on": on.isoformat(), "scale": scale, "people": rules.people, **nutrition(lines, rules.people)}


def nutrition(lines: list[dict], people: int) -> dict:
    """Per person, from the USDA entry behind every ingredient."""
    tot = dict.fromkeys(("kcal", "protein", "fat", "carbs", "fibre"), 0.0)
    for l in lines:
        if l["state"] != "skip":
            ing = C.get(l["id"])
            for key in tot:
                tot[key] += getattr(ing, key) * l["g"] / 100 / max(people, 1)
    return tot


def unsafe(lines: list[dict], rules: Rules) -> list[str]:
    """Second, separate look at a finished dish: anything in the pan that should not be. Must always be empty."""
    return [f"{C.get(l['id']).name}: {w}" for l in lines if l["state"] != "skip" and (w := why_not(l["id"], rules))]


def score(d: dict) -> float:
    """Higher is better: cook what is about to turn, use what is there, keep shopping and fuss low."""
    r, lines = d["recipe"], [l for l in d["lines"] if l["state"] != "skip"]
    home = sum(l["state"] == "home" for l in lines) / max(1, len(lines))
    fresh_buys = sum(C.get(i).perishable for i in d["buys"])
    swaps = sum(l["id"] != l["was"] for l in lines)
    skipped = len(d["lines"]) - len(lines)
    return (3.2 * min(1.5, d["rescue"] / (110 * d["people"])) + 1.1 * home - .28 * len(d["buys"]) - .12 * fresh_buys
            - .16 * swaps - .05 * skipped - .6 * d["gaps"] - .45 * r.id.startswith("mix.") - r.total / 240 - .08 * (r.level - 1))


def ideas(shelf: dict, rules: Rules, on: date, meal: str | None = None, book: dict | None = None, max_buys: int | None = None) -> list[dict]:
    """Every dish this kitchen can make, best first."""
    found = (resolve(r, shelf, rules, on, max_buys=max_buys) for r in (C.recipes() if book is None else book).values() if not meal or meal in r.meals)
    return sorted((d for d in found if d), key=score, reverse=True)


def pack(i: str, grams: float) -> float:
    """How much you would actually have to buy."""
    ing = C.get(i)
    if not ing.perishable:
        return grams
    size = ing.piece if ing.piece >= 40 else 30 if ing.glyph in ("herb", "ringlet") or i in ("basil", "mint", "curry_leaves") else 200
    return max(1, math.ceil(grams / size - .05)) * size


def take(shelf: dict, d: dict, on: date) -> dict:
    """The shelf after cooking a dish, with the rest of every bought pack put away."""
    s = {i: dict(e) for i, e in shelf.items()}
    for i, g in d["uses"].items():
        s[i]["g"] -= g
        if s[i]["g"] < 3:
            del s[i]
        elif not s[i]["by"] and (ing := C.get(i)).aisle == "tins" and s[i]["g"] % ing.piece >= 3:
            s[i]["by"] = (on + timedelta(days=ing.days)).isoformat()  # ponytail: an opened tin dates every tin of that food, which errs early
    for i, g in d["buys"].items():
        rest = pack(i, g) - g
        if rest >= 3:
            ing = C.get(i)
            s[i] = {"g": rest + s.get(i, {}).get("g", 0), "by": (on + timedelta(days=ing.days)).isoformat() if ing.days else None}
    return s


def plan(shelf: dict, rules: Rules, start: date, days: int, meals: tuple[str, ...] = ("B", "L", "D"), fixed: dict | None = None,
         ban: frozenset = frozenset(), done: frozenset = frozenset(), book: dict | None = None, tries: int = 5, seed: int = 0) -> dict:
    """Fill a tiffin: one dish per (day, meal).

    Greedy in cooking order, because a dish eaten tonight changes what is left tomorrow. A greedy run can paint itself
    into a corner, so a few seeded variations are tried and the best total wins. Same inputs, same plan.
    """
    book = C.recipes() if book is None else book
    fixed = fixed or {}
    best = None
    for t in range(tries):
        rng = random.Random(seed * 101 + t)
        left, slots, total = shelf, {}, 0.0
        seen: set[str] = {rid for rid in fixed.values()}
        for n in range(days):
            on = start + timedelta(days=n)
            mains: list[str] = []
            for m in meals:
                key = f"{n}{m}"
                if key in done:
                    continue
                d = resolve(book[fixed[key]], left, rules, on) if fixed.get(key) in book else None
                if d is None:
                    ranked = []
                    for r in book.values():
                        if m in r.meals and r.id not in seen and r.id not in ban and (x := resolve(r, left, rules, on)):
                            repeat = sum(slots[k]["recipe"].cuisine == r.cuisine for k in slots if k[0] == key[0])
                            again = r.lines[0].id in mains
                            method = r.id.startswith("mix.") and any(x2["recipe"].id.split(".")[:2] == r.id.split(".")[:2] for x2 in slots.values())
                            ranked.append((score(x) - .22 * repeat - .5 * again - .7 * method + (rng.random() * .5 if t else 0), r.id, x))
                    d = max(ranked, key=lambda z: z[:2])[2] if ranked else None
                if d:
                    seen.add(d["recipe"].id)
                    mains.append(d["recipe"].lines[0].id)
                    slots[key] = d
                    total += score(d)
                    left = take(left, d, on)
                else:
                    total -= 3
        if best is None or total > best[0]:
            best = (total, slots, left)
    _, slots, left = best
    if rules.kcal:
        slots, left = _fit_calories(shelf, rules, start, days, meals, slots)
    end = start + timedelta(days=days)
    return {"slots": slots, "left": left, "days": days, "meals": list(meals), "start": start.isoformat(),
            "shopping": shopping(slots), "rescued": rescued(shelf, slots), "at_risk": at_risk(shelf, end), "spoils": at_risk(left, end)}


def _fit_calories(shelf, rules, start, days, meals, slots):
    """Cook slightly more or less of each dish so a day lands near the target. Portions stay between 70% and 160%."""
    share = {"B": .25, "L": .35, "D": .4, "S": .1}
    want = rules.kcal * min(1.0, sum(share[m] for m in meals))
    left, out = shelf, {}
    for n in range(days):
        on = start + timedelta(days=n)
        today = [slots[k] for k in (f"{n}{m}" for m in meals) if k in slots]
        kcal = sum(d["kcal"] for d in today)
        f = max(.7, min(1.6, want / kcal)) if kcal else 1.0
        for m in meals:
            if (d := slots.get(f"{n}{m}")):
                d = resolve(d["recipe"], left, rules, on, scale=f) or resolve(d["recipe"], left, rules, on) or d
                out[f"{n}{m}"] = d
                left = take(left, d, on)
    return out, left


def shopping(slots: dict) -> dict[str, float]:
    need: dict[str, float] = {}
    for d in slots.values():
        for i, g in d["buys"].items():
            need[i] = need.get(i, 0) + g
    return {i: pack(i, g) for i, g in need.items()}


def at_risk(shelf: dict, by: date) -> dict[str, float]:
    """Food on this shelf that will be past its date by ``by``."""
    return {i: e["g"] for i, e in shelf.items() if (d := days_left(e, by)) is not None and d <= 0}


def rescued(shelf: dict, slots: dict, horizon: int = 3) -> float:
    """Grams cooked that had ``horizon`` days or fewer left when cooked."""
    g = 0.0
    for d in slots.values():
        on = date.fromisoformat(d["on"])
        for i, used in d["uses"].items():
            if i in shelf and (n := days_left(shelf[i], on)) is not None and 0 <= n <= horizon:
                g += used
    return g


def blockers(r: C.Recipe, rules: Rules) -> list[str]:
    """Why a dish is off the menu in this kitchen, in plain words."""
    out = [f"{C.get(l.id).name} {w}" for l in r.lines if l.essential and (w := why_not(l.id, rules))]
    if tool_fit(r, rules) is None:
        out.append("needs " + " or ".join(" and ".join(C.TOOLS[t].lower() for t in sorted(alt - rules.tools)) for alt in r.tools))
    if r.total > rules.max_minutes:
        out.append(f"takes {r.total} minutes")
    if r.level > rules.max_level:
        out.append("is above your chosen skill level")
    if rules.cuisines and r.cuisine not in rules.cuisines:
        out.append(f"is {r.cuisine}")
    for l in r.lines:
        if not l.essential and not l.optional and not allowed(l.id, rules) and not any(allowed(s, rules) for s in _stand_ins(l.id, True)):
            out.append(f"{C.get(l.id).name} {why_not(l.id, rules)} and has no good swap")
    return out


def loosen(shelf: dict, rules: Rules, on: date, meal: str | None = None) -> list[tuple[str, int]]:
    """When little fits, say which single change would open the most dishes. Never suggests relaxing an allergy or a diet."""
    now = len(ideas(shelf, rules, on, meal))
    tries = []
    if rules.mode != "shop":
        step = "few" if rules.mode == "have" else "shop"
        tries.append((MODES[step][0], replace(rules, mode=step)))
    if rules.cuisines:
        tries.append(("Any cuisine", replace(rules, cuisines=frozenset())))
    if rules.max_minutes < 60:
        tries.append(("Up to an hour", replace(rules, max_minutes=60)))
    if rules.max_level < 2:
        tries.append(("Some skill", replace(rules, max_level=2)))
    gains = [(label, len(ideas(shelf, r, on, meal)) - now) for label, r in tries]
    return sorted((g for g in gains if g[1] > 0), key=lambda g: -g[1])
