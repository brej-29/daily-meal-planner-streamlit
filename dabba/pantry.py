"""Plain-language input without a model: what is in the kitchen, and what somebody feels like eating."""
from __future__ import annotations

import difflib
import re
from dataclasses import replace
from datetime import date, timedelta

from . import catalog as C
from .engine import Rules

WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "ten": 10, "dozen": 12,
         "half": .5, "quarter": .25, "couple": 2, "few": 3, "some": 0, "½": .5, "¼": .25, "¾": .75}
UNITS = {"kg": 1000, "kilo": 1000, "kilos": 1000, "g": 1, "gram": 1, "grams": 1, "ml": 1, "l": 1000, "litre": 1000, "litres": 1000, "liter": 1000,
         "lb": 454, "oz": 28, "tbsp": 15, "tsp": 5, "cup": 180, "cups": 180, "handful": 35, "bunch": 60, "bag": 200, "bags": 200, "pack": 250, "packet": 250,
         "packets": 250, "tub": 400, "pot": 300, "jar": 250, "bottle": 400, "carton": 1000, "block": 280, "loaf": 600, "head": 0, "bulb": 40, "thumb": 15}
TURNING = re.compile(r"\b(going (?!spare|begging)\w+|go off|about to \w+|on (?:its|their|the) (?:last|way out|turn)\b|last (?:day|legs)|wilt\w*|soft(?:ening)?|bruised|old|(?:over)?ripe|use up"
                     r"|needs? (?:using|eating|cooking|finishing)|(?:must|needs? to|has to|have to|should|got to|gotta) (?:be )?(?:used?|eat(?:en)?|cook(?:ed)?|go|finish(?:ed)?)|(?:nearly|almost|just about) (?:gone|off|bad|dead|past)"
                     r"|expir\w+ (?:today|tomorrow|soon)|best before (?:today|tomorrow)|turning|sad|tired|limp|stale|mushy|squishy|spotty|yellowing|browning|wrinkl\w+|droop\w*|shrivel\w*|floppy|asap|soon"
                     r"|(?<!bought )(?<!got )(?<!made )(?:today|tonight|tomorrow)|won'?t last|past (?:its|their) best|opened)\b")
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
BY_DAY = re.compile(rf"\b(?:by|before|until|till|on) ({'|'.join(DAYS)})\b")
OPEN = re.compile(r"\b(opened|open|half|rest of|leftover)\b")
FROZEN = re.compile(r"\b(frozen|freezer)\b")
AGO = re.compile(r"\b(\d+)\s+days? ago\b")
TODAY = re.compile(r"\b(today|tonight|last (?:legs|day))\b")
NOT_HAVE = re.compile(r"\b(no|out of|don'?t have|haven'?t got|ran out of|run out of|without|finished|used up|ate all|(?:to|must|should) buy|need(?:s)? more|shopping list)\b")


def _index():
    return sorted(C.aliases().items(), key=lambda kv: -len(kv[0]))


def find(text: str) -> tuple[str, int, int] | None:
    """Longest known food name in the text, forgiving small typos. Returns (id, start, end)."""
    low = text.lower()
    for name, i in _index():
        if m := re.search(rf"(?<![\w-]){re.escape(name)}(?:e?s)?(?![\w-])", low):
            return i, m.start(), m.end()
    for m in re.finditer(r"[a-z]{5,}", low):
        if close := difflib.get_close_matches(m.group(), C.aliases(), n=1, cutoff=.84):
            return C.aliases()[close[0]], m.start(), m.end()
    return None


def typical(i: str) -> float:
    """A sensible amount when nobody says how much."""
    ing = C.get(i)
    if ing.aisle in ("basics", "dry"):
        return 400.0
    if ing.aisle == "spices":
        return 40.0
    if i == "egg":
        return 300.0
    if i == "garlic":
        return 40.0
    if ing.glyph in ("herb", "ringlet") or i in ("basil", "mint"):
        return 30.0
    return ing.piece if ing.piece >= 100 else ing.piece * 3 if ing.piece >= 15 else 250.0


def _grams(chunk: str, i: str) -> float:
    ing, low = C.get(i), chunk.lower()
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:x\s*)?(kg|kilos?|grams?|g|ml|litres?|liter|l|lb|oz|tbsp|tsp|cups?)\b", low)
    if m:
        return float(m[1].replace(",", ".")) * UNITS[m[2]]
    n = None
    if m := re.search(r"\b(\d+)\s*/\s*(\d+)\b", low):
        n = int(m[1]) / max(1, int(m[2]))
    elif m := re.search(r"\d+(?:[.,]\d+)?", low):
        n = float(m[0].replace(",", "."))
    else:
        hits = [WORDS[w] for w in re.findall(r"[a-z]+|[½¼¾]", low) if w in WORDS]
        hits = [h for h in hits if h != 1] or hits
        n = hits[0] if hits else None
    unit = next((u for u in re.findall(r"[a-z]+", low) if u in UNITS and len(u) > 2), None)
    if re.search(r"\b(tins?|cans?)\b", low):
        return (n or 1) * (ing.piece if ing.piece >= 100 else 240)
    if unit == "bunch" and ing.glyph not in ("herb", "ringlet") and i not in ("basil", "mint"):
        return (n or 1) * 200
    if unit and UNITS[unit]:
        return (n or 1) * UNITS[unit]
    if n:
        return n * (ing.piece or typical(i))
    return typical(i)


def shelf_life(i: str, today: date, days: int | None = None) -> str | None:
    if days is None and C.get(i).aisle == "tins":  # the days in the data are for an opened tin; a sealed one keeps
        return None
    d = C.get(i).days if days is None else days
    return (today + timedelta(days=d)).isoformat() if (C.get(i).days or days is not None) else None


def read(text: str, today: date) -> tuple[dict, list[str]]:
    """'half a cabbage, 3 eggs, spinach going off' becomes shelf entries, plus anything we did not recognise."""
    found, unknown, last = {}, [], None
    for chunk in re.split(r"[,;:\n•!?]+|\band\b|\bplus\b|\balso\b|\bbut\b|\.(?=\s|$)|&", re.sub(r"[()]", " ", text)):
        chunk = chunk.strip(" .-")
        if not chunk or NOT_HAVE.search(chunk.lower()):
            continue
        hit = find(chunk)
        if not hit:
            if last and C.get(last).days and TURNING.search(chunk.lower()):  # "broccoli, and it's yellowing" is about the broccoli
                found[last]["by"] = shelf_life(last, today, 0 if TODAY.search(chunk.lower()) else 1)
                continue
            if words := re.sub(r"[^A-Za-z ]", "", chunk).strip():
                unknown.append(words[:40])
            continue
        i, a, b = hit
        last = i
        rest = chunk[:a] + " " + chunk[b:]
        low = rest.lower()
        days = None
        ago = AGO.search(low)
        if ago:
            rest = low = low.replace(ago[0], "")
        if C.get(i).days and (TURNING.search(low) or TURNING.search(chunk.lower())):
            days = 0 if TODAY.search(low) else 1
        if C.get(i).aisle == "tins" and OPEN.search(low):
            days = C.get(i).days
        if C.get(i).days and (m := BY_DAY.search(low)):
            days = (DAYS.index(m[1]) - today.weekday()) % 7
        if m := re.search(r"\b(\d+)\s+days?\b", low):
            days, rest = int(m[1]), rest.lower().replace(m[0], "")
        if ago and C.get(i).days and "cook" not in low:  # bought or opened a while back: take that off its usual life
            days = max(0, min(C.get(i).days - int(ago[1]), 1 if "opened" in low else 99))
        g = _grams(rest, i)
        if i in found:
            found[i]["g"] += g
        else:
            found[i] = {"g": g, "by": None if days is None and FROZEN.search(chunk.lower()) else shelf_life(i, today, days)}
    return found, unknown


_NAMES = {"gluten": "gluten|wheat", "milk": "(?:cow'?s )?milk|dairy|lactose", "egg": "eggs?", "peanut": "peanuts?|(?<!tree )nuts?", "treenut": "tree ?nuts?|nuts?|almonds?|cashews?|walnuts?",
          "soy": "soya?", "sesame": "sesame", "fish": "fish", "crustacean": "shellfish|crustaceans?|prawns?|shrimps?|crab", "mollusc": "shellfish|molluscs?|mussels?|squid",
          "celery": "celery", "mustard": "mustard", "sulphite": "sul(?:ph|f)ites?", "coconut": "coconuts?"}
_ONE = f"(?:any |a |to )?(?:{'|'.join(_NAMES.values())})"
_LIST = rf"{_ONE}(?:\s*(?:,|\band\b|\bor\b|&)+\s*{_ONE})*"
_ALLERGY = re.compile(rf"\b(?:(?:allerg(?:y|ic|ies)|intoleran(?:t|ce)) (?:to|of)|(?:can'?t|cannot|can not|mustn'?t|must not) (?:have|eat|touch)) ({_LIST})\b|\b({_LIST})[- ](?:free\b|allerg|intoleran)")
LOOSEN = re.compile(r"\b(?:drop|remove|erase|delete|clear|forget|ignore|lift|cancel|turn\b.*\boff|switch\b.*\b(?:off|from)|no longer|fine again|ok again|okay again|(?:not|isn'?t|aren'?t) (?:allerg\w+|vegan|vegetarian|on a diet))\b")
_GUARDED = re.compile(r"\ballerg|\bintoleran|\bvegan|\bvegetarian|\bdiet\b|\bnever (?:list|food)")


def allergies(text: str) -> set[str]:
    """Allergies somebody states outright. A model may miss one, so this is read by rules as well."""
    out = set()
    for s in re.split(r"[.!?;\n]+", text.lower().replace("\u2019", "'")):
        if LOOSEN.search(s):
            continue
        if re.search(r"\bc(?:o)?eliac", s):
            out.add("gluten")
        for m in [*_ALLERGY.finditer(s), *(re.finditer(rf"\b(?:no|avoid|without) ({_LIST})\b()", s) if "allerg" in s else ())]:
            out |= {a for a, names in _NAMES.items() if re.search(rf"\b(?:{names})\b", m[1] or m[2])}
    return out


def loosens(text: str) -> bool:
    """Somebody asks to drop an allergy or a diet. Only a person may do that, by hand."""
    return any(LOOSEN.search(s) and _GUARDED.search(s) for s in re.split(r"[.!?;\n]+", text.lower().replace("\u2019", "'")))


def crave(text: str, rules: Rules) -> tuple[Rules, dict]:
    """Turn a wish into filters. Returns new rules and {"meal", "want": ids, "said": labels}. It can tighten safety, never loosen it."""
    low, said, want = text.lower(), [], set()
    avoid, never = set(rules.avoid) | (heard := allergies(text)), set(rules.never)
    said += [f"No {C.ALLERGENS[a].lower()}" for a in C.ALLERGENS if a in heard]
    free = r"(?:no|without|free of|allergic to|can'?t have|avoid|not)\s+(?:any\s+|eat\s+)?"
    for a, label in C.ALLERGENS.items():
        names = {"milk": "dairy|milk|lactose", "treenut": "tree nuts?|nuts?", "peanut": "peanuts?|nuts?", "gluten": "gluten|wheat", "soy": "soya?",
                 "crustacean": "shellfish|crustaceans?", "mollusc": "shellfish|molluscs?", "egg": "eggs?"}.get(a, a)
        if re.search(rf"{free}(?:{names})\b|\b(?:{names})[- ]free\b|\b(?:{names}) allergy\b", low):
            avoid.add(a)
            said.append(f"No {label.lower()}")
    diet = rules.diet
    for d, word in (("vegan", "vegan"), ("jain", "jain"), ("vegetarian", r"veg(?:gie|etarian)"), ("pescatarian", "pescatarian")):
        if re.search(rf"\b{word}\b", low) and diet in ("any", "no_pork", "no_beef", "pescatarian"):
            diet = d
            said.append(C.DIETS[d][0])
            break
    cuisines = {c for c in C.cuisines() if c.lower() in low}
    said += sorted(cuisines)
    minutes, level = rules.max_minutes, rules.max_level
    if m := re.search(r"(\d+)\s*min", low):
        minutes = max(10, int(m[1]))
    elif re.search(r"\b(quick|fast|hurry|rushed|lazy|tired)\b", low):
        minutes = min(minutes, 20)
    if minutes != rules.max_minutes:
        said.append(f"Under {minutes} min")
    if re.search(r"\b(easy|simple|lazy|tired|beginner)\b", low):
        level = 1
        said.append("Easy")
    meal = next((k for k, v in C.MEALS.items() if v.lower() in low), None)
    if meal:
        said.append(C.MEALS[meal])
    for chunk in re.split(r",|\band\b|\bwith\b|\bor\b|\bbut\b", low):
        if hit := find(chunk):
            i = hit[0]
            if NOT_HAVE.search(chunk) or re.search(r"\b(not|hate|avoid|free|allerg\w+|can'?t)\b", chunk):
                if not any(a in avoid for a in C.get(i).allergens):
                    never.add(i)
                    said.append(f"No {C.get(i).name}")
            else:
                want.add(i)
                said.append(C.get(i).name.capitalize())
    if re.search(r"\b(spicy|hot|chilli|fiery)\b", low) and not re.search(r"\bnot (?:too )?(?:spicy|hot)\b", low):
        want |= {"green_chilli", "chilli_flakes"}
        said.append("Spicy")
    vessel = "soup" if re.search(r"\b(soup|brothy|broth)\b", low) else "curry" if "curry" in low else "salad" if "salad" in low else None
    if vessel:
        said.append(vessel.capitalize())
    new = replace(rules, avoid=frozenset(avoid), never=frozenset(never), diet=diet, cuisines=frozenset(cuisines) or rules.cuisines,
                  max_minutes=minutes, max_level=level)
    return new, {"meal": meal, "want": want, "base": vessel, "said": list(dict.fromkeys(said))}
