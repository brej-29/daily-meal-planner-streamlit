"""Cooking without a recipe: the handful of formulas every good home cook falls back on, filled from this shelf.

Fried rice, a curry, a soup, a frittata and a traybake all work with almost any vegetable, if hard things go in first and
leaves go in last. No model is involved. Every dish made here is an ordinary Recipe, so it passes through the same
``engine.resolve`` and the same second safety look as the cookbook.

The id holds the whole dish, ``mix.METHOD.BASE.VEG+VEG.PROTEIN.SAUCE``, so it can be rebuilt later without storing anything.
"""
from __future__ import annotations

from . import catalog as C
from . import engine as E

HARD = {"potato", "sweet_potato", "carrot", "beetroot", "squash", "cauliflower", "broccoli", "green_beans", "okra", "aubergine", "celery"}
SOFT = {"courgette", "red_pepper", "green_pepper", "mushroom", "cabbage", "red_cabbage", "leek", "sweetcorn", "peas", "edamame", "tomato", "cherry_tomato", "bean_sprouts"}
LEAF = {"spinach", "kale", "chard", "bok_choy", "rocket"}
COOKED = HARD | SOFT | LEAF
RAW = {"cucumber", "tomato", "cherry_tomato", "lettuce", "rocket", "radish", "carrot", "red_pepper", "green_pepper", "celery", "spinach", "cabbage", "red_cabbage", "avocado", "sweetcorn", "apple"}
TINNED = ["chickpeas", "kidney_beans", "black_beans", "white_beans"]
SOY = ["firm_tofu", "smoked_tofu", "tempeh"]
MEAT = ["chicken_thigh", "chicken_breast", "pork_loin", "beef_mince", "lamb_mince", "turkey_mince", "pork_mince", "bacon"]
SEA = ["prawns", "salmon", "white_fish"]
NUTS = ["peanuts", "cashews", "almonds", "walnuts"]
RICE = {"cooked_rice": 350, "basmati_rice": 140, "brown_rice": 140, "risotto_rice": 140, "quinoa": 130}
NOODLE = {"egg_noodles": 150, "rice_noodles": 150, "soba": 150}
PASTA = {"pasta": 180, "gf_pasta": 180}
BREAD = {"chapati": 135, "flatbread": 180, "tortilla": 144, "corn_tortilla": 130, "bread": 160, "gf_bread": 160}
GRAMS = {**RICE, **NOODLE, **PASTA, **BREAD, "couscous": 130, "bulgur": 130, "egg": 200, "red_lentils": 130, "moong_dal": 130, "prawns": 220, "salmon": 260, "white_fish": 260, "bacon": 120, "paneer": 200,
         "feta": 100, "cheddar": 70, "mozzarella": 125, "parmesan": 40, "ricotta": 150, "hummus": 120, "tuna": 110, "canned_tomato": 400, "coconut_milk": 300, "tomato": 350, "yogurt": 200, "coconut_yogurt": 200,
         **dict.fromkeys(TINNED, 240), **dict.fromkeys(SOY, 240), **dict.fromkeys(MEAT[:7], 280), **dict.fromkeys(NUTS, 50)}

# method: name, meals, level, hands-on, total, tools, plate, bases, how many vegetables, vegetables, proteins, protein needed?, sauces
M = {
    "fried": ("fried rice", "L,D", 1, 15, 20, "hob", "bowl rice #F2D9A0", [*RICE], (1, 3), COOKED, ["egg", *SOY, *MEAT, "prawns", *NUTS], False, []),
    "noodles": ("noodles", "L,D", 1, 15, 20, "hob", "bowl noodles #D9A04A", [*NOODLE], (1, 3), COOKED, [*SOY, "egg", *MEAT, "prawns", *NUTS], False, []),
    "curry": ("curry", "L,D", 1, 15, 35, "hob", "karahi curry #D2691E", [*RICE, *BREAD, ""], (1, 3), COOKED, [*TINNED, "paneer", *SOY, "red_lentils", "moong_dal", *MEAT[:4], *SEA], False, ["canned_tomato", "coconut_milk", "tomato"]),
    "dry": ("stir-fried with spices", "L,D", 1, 15, 25, "hob", "plate hash #D7A13B", [*BREAD, *RICE], (1, 2), COOKED, ["paneer", *TINNED, *SOY, "egg"], False, []),
    "soup": ("soup", "L,D", 1, 10, 30, "hob", "bowl soup #DE8F3C", [*BREAD, ""], (1, 3), COOKED, ["red_lentils", *TINNED, "moong_dal", "chicken_thigh"], True, []),
    "pasta": ("pasta", "L,D", 1, 15, 20, "hob", "bowl pasta #F3C64E", [*PASTA], (1, 2), COOKED, ["parmesan", "feta", "ricotta", "cheddar", "mozzarella", *TINNED, "bacon", "tuna", *MEAT[:2], "prawns", *NUTS], False, []),
    "frittata": ("frittata", "B,L,D", 1, 12, 20, "hob", "plate omelette #F8C83C", [""], (1, 3), COOKED, ["egg"], True, []),
    "tray": ("traybake", "L,D", 1, 10, 45, "oven/airfryer", "plate traybake #D98F3F", [""], (2, 3), HARD | {"courgette", "red_pepper", "green_pepper", "cherry_tomato", "mushroom", "red_cabbage"}, [*MEAT[:3], *SEA[1:], "feta", "paneer", *TINNED, *SOY], True, []),
    "bowl": ("bowl", "L,D", 1, 15, 15, "kettle/hob/microwave", "bowl salad #E9C877", ["couscous", "bulgur"], (1, 3), RAW, [*TINNED, "feta", "tuna", "smoked_tofu", "hummus"], True, []),
    "salad": ("salad", "L,D", 1, 12, 12, "none", "bowl salad #9CC25A", [*BREAD], (2, 3), RAW, [*TINNED, "feta", "tuna", "mozzarella", "smoked_tofu"], True, []),
    "wrap": ("wraps", "L,D", 1, 12, 12, "none", "plate flatbread #E0B05A", ["tortilla", "corn_tortilla", "chapati", "flatbread"], (1, 2), RAW, ["hummus", *TINNED, "cheddar", "feta", "tuna", "smoked_tofu"], True, []),
    "jacket": ("jacket potatoes", "L,D", 1, 8, 15, "microwave", "plate traybake #D9A35F", ["potato", "sweet_potato"], (1, 2), RAW | {"peas", "sweetcorn"}, ["cheddar", *TINNED, "feta", "tuna", "hummus"], True, []),
    "mwrice": ("rice bowl", "L,D", 1, 10, 20, "microwave", "bowl rice #FFFDF5", [*RICE], (1, 3), {"peas", "sweetcorn", "spinach", "broccoli", "edamame", "kale", "cabbage", "carrot", "green_beans", "red_pepper"}, [*TINNED, "smoked_tofu", "firm_tofu", "edamame", "tuna"], True, []),
}
PLURAL = {"chickpeas": "chickpea", "peanuts": "peanut", "cashews": "cashew", "almonds": "almond", "walnuts": "walnut", "rice_noodles": "rice noodle", "prawns": "prawn", "kidney_beans": "kidney bean", "black_beans": "black bean",
          "white_beans": "white bean", "red_lentils": "lentil", "green_beans": "green bean", "cherry_tomato": "cherry tomato", "peas": "pea", "firm_tofu": "tofu", "chicken_thigh": "chicken", "chicken_breast": "chicken", "pork_loin": "pork",
          "flatbread": "naan"}


def portion(v: str, of: int) -> float:
    return {1: 350, 2: 200, 3: 140}[of] * (.5 if v in LEAF | {"lettuce", "rocket", "radish"} else 1)


def _list(ids) -> str:
    w = ["{" + i + "}" for i in ids]
    return w[0] if len(w) == 1 else ", ".join(w[:-1]) + " and " + w[-1]


def _veg_steps(veg, liquid: bool = False) -> list[str]:
    """Hard things first, leaves last. That is most of cooking."""
    hard, soft, leaf = ([v for v in veg if v in g] for g in (HARD, SOFT, LEAF))
    out = []
    if hard:
        out.append(f"Cut the {_list(hard)} small, about 1 cm. Add with a splash of water, cover, and cook until a knife slides in (10 min).")
    if soft:
        out.append(f"Slice the {_list(soft)}, add and {'cook' if liquid else 'fry over high heat'} until soft{'' if liquid else ' and golden at the edges'} (5 min).")
    if leaf:
        out.append(f"Shred the {_list(leaf)} and stir through until wilted (2 min).")
    return out


def build(rid: str) -> C.Recipe | None:
    """Rebuild a dish from its id. None for anything that is not a valid one: ids can come from a saved file."""
    part = rid.split(".")
    if len(part) != 6 or part[0] != "mix" or part[1] not in M:
        return None
    _, how, base, vegs, prot, sauce = part
    veg = tuple(v for v in vegs.split("+") if v)
    name, meals, level, hands, total, tools, plate, bases, (_, most), pool, prots, _, sauces = M[how]
    if base not in (*bases, "") or not veg or len(veg) > most or not set(veg) <= pool or prot not in (*prots, "") or sauce not in (*sauces, "") or len({base, *veg, prot, sauce} - {""}) < len([x for x in (base, *veg, prot, sauce) if x]):
        return None
    g: dict[str, float] = {}
    if base:
        g[base] = GRAMS.get(base, 500) if how not in ("curry", "soup") or base in BREAD else GRAMS[base]
    for v in veg:
        g[v] = portion(v, len(veg))
    if prot:
        g[prot] = GRAMS[prot]
    if sauce:
        g[sauce] = GRAMS[sauce]
    extra: dict[str, float] = {}  # seasoning: used if it is there, never a reason to fail
    fry_first = [] if not prot or prot in (*NUTS, *TINNED) else [f"Cut the {{{prot}}} into bites. Fry in half the {{vegetable_oil}} over high heat until " + (
        "just opaque" if prot in SEA else "golden all over" if prot in (*SOY, "paneer") else "browned, with no pink left") + (" (4 min)." if prot in (*SEA, *SOY, "paneer") else " (8 min).") + " Lift out."]
    back = f"Return the {{{prot}}}" if fry_first else f"Stir in the drained {{{prot}}}" if prot in TINNED else f"Scatter over the {{{prot}}}" if prot else ""
    if how in ("fried", "noodles"):
        extra = {"garlic": 8, "ginger": 8, "spring_onion": 20, "soy_sauce": 24, "sesame_oil": 6, "chilli_flakes": 1}
        cook = [] if base == "cooked_rice" else [f"Cook the {{{base}}}, rinse under cold water and drain well ({'12' if base in RICE else '5'} min)."]
        if prot == "egg":
            fry_first, back = ["Scramble the {egg} in half the {vegetable_oil} until just set (1 min). Lift out."], "Return the {egg}"
        steps = [*cook, *fry_first, "Fry the {garlic} and {ginger} in the rest of the {vegetable_oil} (1 min).", *_veg_steps(veg),
                 f"Turn the heat right up. Add the {{{base}}} and leave it alone between stirs so it catches a little (4 min).", f"{back or 'Season'}{' and season' if back else ''} with {{soy_sauce}}, {{sesame_oil}} and {{chilli_flakes}}. Top with {{spring_onion}}."]
    elif how in ("curry", "dry"):
        extra = {"onion": 110, "garlic": 10, "ginger": 10, "cumin": 3, "turmeric": 2, "coriander_seed": 3, "garam_masala": 3, "chilli_flakes": 1, "coriander": 10}
        first = ["Soften the {onion} in the {vegetable_oil} (6 min). Add the {garlic}, {ginger}, {cumin}, {turmeric}, {coriander_seed} and {chilli_flakes} and stir until it smells good (1 min)."]
        serve = f" Serve with {{{base}}}." if base else ""
        if prot == "egg":
            fry_first, back = [], "Crack in the {egg} and stir until set (2 min), then season"
        rice = [f"Cook the {{{base}}} ({'25' if base == 'brown_rice' else '12'} min)."] if base in RICE and base != "cooked_rice" else [f"Heat the {{{base}}} until steaming (3 min)."] if base == "cooked_rice" else []
        if how == "curry":
            if prot in ("red_lentils", "moong_dal"):
                fry_first, wet = [], f"Add the {{{sauce}}}, the rinsed {{{prot}}} and 500 ml of water. Simmer until the lentils are soft (18 min)."
                back = ""
            else:
                wet = f"Add the {{{sauce}}} and half a tin of water. Simmer until it thickens (10 min)."
            steps = [*rice, *fry_first, *first, *_veg_steps(veg, True), wet, f"{back + ', then season with' if back else 'Season with'} {{garam_masala}} and {{salt}} (2 min). Top with {{coriander}}.{serve}"]
        else:
            steps = [*rice, *fry_first, *first, *_veg_steps(veg), f"{back + ' with' if back else 'Season with'} {{garam_masala}} and {{salt}}. Top with {{coriander}}.{serve}"]
    elif how == "soup":
        extra = {"onion": 110, "garlic": 8, "stock": 300, "cumin": 2, "thyme": 1, "lemon": 15}
        g["water"] = 800
        pulse = prot in ("red_lentils", "moong_dal")
        steps = ["Soften the {onion} and {garlic} in the {vegetable_oil} with the {cumin} and {thyme} (6 min).", *([f"Cut the {{{prot}}} into bites, add and brown until no pink is left (8 min)."] if prot == "chicken_thigh" else []), *_veg_steps(veg, True),
                 f"Add the {{stock}}, {{water}}{f' and rinsed {{{prot}}}' if pulse else f' and drained {{{prot}}}' if prot in TINNED else ''}. Simmer until everything is soft ({'18' if pulse else '12'} min).",
                 "Crush some of it against the side of the pan to thicken it. Season with {salt}, {black_pepper} and {lemon}." + (f" Eat with {{{base}}}." if base else "")]
    elif how == "pasta":
        extra = {"garlic": 10, "chilli_flakes": 1, "lemon": 15, "basil": 8, "parsley": 8}
        cheese = prot in ("parmesan", "feta", "ricotta", "cheddar", "mozzarella")
        if prot == "tuna" or cheese:
            fry_first, back = [], f"Take it off the heat and fold in the {{{prot}}}"
        steps = [f"Boil the {{{base}}} in salted water until just short of done (9 min). Save a mug of the water.", *fry_first, "Warm the {garlic} and {chilli_flakes} in the {vegetable_oil} (1 min).", *_veg_steps(veg),
                 f"Add the {{{base}}} and a splash of its water, and toss until glossy (2 min).", f"{back or 'Season'}{' and season' if back else ''} with {{lemon}}, {{black_pepper}} and whatever herbs you have: {{basil}}, {{parsley}}."]
    elif how == "frittata":
        g["egg"] = 250
        extra = {"onion": 80, "garlic": 5, "cheddar": 40, "chives": 5}
        steps = ["Soften the {onion} and {garlic} in the {vegetable_oil} in a frying pan (5 min).", *_veg_steps(veg), "Beat the {egg} with {salt} and {black_pepper}. Pour over, scatter on the {cheddar}, cover, and cook on low until the top is just set (8 min).", "Rest, then cut into wedges. Top with {chives}."]
    elif how == "tray":
        extra = {"onion": 110, "garlic": 12, "paprika": 4, "oregano": 2, "lemon": 20}
        g["vegetable_oil"] = 24
        late = prot in (*SEA, *TINNED, "feta", "paneer")
        steps = [f"Heat the oven to 200 °C. Cut the {_list(veg)} and {{onion}} into 2 cm pieces. Toss with the {{vegetable_oil}}, {{paprika}}, {{oregano}}, whole {{garlic}} cloves and {{salt}}.",
                 f"Roast in one layer{'' if late else f' with the {{{prot}}} on top'} ({'25' if late else '35'} min).", *([f"Add the {{{prot}}} and roast until {'it flakes' if prot in SEA else 'hot and golden'} (12 min)."] if late else []),
                 "Squeeze the {lemon} over." + (" Check the middle of the meat: no pink." if prot in MEAT else "")]
    elif how in ("bowl", "salad", "wrap"):
        extra = {"red_onion": 30, "olive_oil": 20, "lemon": 20, "parsley": 10, "mint": 5, "cumin": 1}
        crumble = prot in ("feta", "mozzarella", "hummus", "smoked_tofu", "cheddar")
        steps = [*([f"Pour 200 ml of boiling water over the {{{base}}} with a pinch of {{salt}}. Cover and leave (8 min), then fluff with a fork."] if how == "bowl" else []),
                 f"Chop the {_list(veg)} and {{red_onion}} small.", f"Toss with the {'' if crumble else 'drained '}{{{prot}}}, {{olive_oil}}, {{lemon}}, {{cumin}}, {{salt}} and {{black_pepper}}. Taste it: more lemon is usually the answer.",
                 f"Pile into the {{{base}}}, fold and eat at once." if how == "wrap" else "Top with {parsley} and {mint}." + (f" Eat with {{{base}}}." if how == "salad" else "")]
    elif how == "jacket":
        extra = {"butter": 20, "spring_onion": 20, "chilli_flakes": 1}
        steps = [f"Prick the {{{base}}} all over. Microwave on high, turning once, until soft in the middle (10 min).", f"Chop the {_list(veg)} small and mix with the {'drained ' if prot in (*TINNED, 'tuna') else ''}{{{prot}}}, {{salt}} and {{black_pepper}}.",
                 "Split, fluff with {butter}, pile the filling in and microwave until hot (2 min). Top with {spring_onion} and {chilli_flakes}."]
    else:  # mwrice
        extra = {"garlic": 4, "soy_sauce": 20, "sesame_oil": 6, "chilli_flakes": 1, "sesame_seeds": 6}
        rice = f"Microwave the {{{base}}} with a splash of water until steaming (3 min)." if base == "cooked_rice" else f"Rinse the {{{base}}}. Microwave in a deep bowl with twice its volume of water, loosely covered, then rest (15 min)."
        steps = [rice, f"Chop the {_list(veg)} small. Microwave covered with a splash of water until tender (4 min).", f"Add the drained {{{prot}}} and heat through (2 min).", "Mix the {garlic}, {soy_sauce}, {sesame_oil} and {chilli_flakes}, spoon over and finish with {sesame_seeds}."]
    if any("{vegetable_oil}" in s for s in steps):
        g.setdefault("vegetable_oil", 15)
    for i in ("salt", "black_pepper"):
        if any("{" + i + "}" in s for s in steps):
            g[i] = 3 if i == "salt" else 1
    lines = [C.Line(i, float(x), essential=i in (base, prot, sauce) or i in veg) for i, x in g.items()]
    lines += [C.Line(i, float(x), optional=True) for i, x in extra.items() if i not in g]
    vessel, look, colour = plate.split()
    shown = [*veg, *([prot] if prot else []), *(i for i in ("coriander", "parsley", "spring_onion", "chives") if i in extra)][:5]
    return C.Recipe(rid, title(how, base, veg, prot), "Improvised", tuple(meals.split(",")), level, hands, total, C.parse_tools(tools), vessel, look,
                    "#F0C987" if sauce == "coconut_milk" else colour, tuple(shown), tuple(lines), tuple(steps))


def title(how: str, base: str, veg: tuple, prot: str) -> str:
    n = lambda i: PLURAL.get(i, C.get(i).name)
    kind = M[how][0]
    if how in ("fried", "mwrice") and base == "quinoa":
        kind = kind.replace("rice", "quinoa")
    if how == "noodles":
        kind = C.get(base).name if base != "egg_noodles" else "noodles"
    if how == "dry":
        names = [C.get(i).name for i in (*veg[:1 if prot else 2], *([prot] if prot else []))]
        return f"Spiced {' and '.join(names)} with {C.get(base).name}"
    words = [*veg[:2], *([prot] if prot and how != "frittata" else [])] if how != "jacket" else [prot, *veg[:1]]
    text = [n(i) for i in dict.fromkeys(words[-2:] if len(words) > 2 else words)]
    if how == "jacket":
        return f"Jacket {'sweet ' if base == 'sweet_potato' else ''}potatoes with {' and '.join(C.get(i).name for i in words)}"
    return f"{' and '.join(text)} {kind}".capitalize()


def ideas(shelf: dict, rules: E.Rules, on) -> dict[str, C.Recipe]:
    """Every formula this shelf can fill, with the most urgent food in front."""
    home = {i for i in shelf if E.allowed(i, rules) and E.grams_at_home(i, shelf, rules, on) >= 20}

    def rank(i):
        return (-E.urgency(E.days_left(shelf[i], on)), -shelf[i]["g"] * (i not in LEAF), i)

    out = {}
    for how, (_, _, _, _, _, tools, _, bases, (least, most), pool, prots, must, sauces) in M.items():
        if not any(t <= rules.tools for t in C.parse_tools(tools)):
            continue
        base = [b for b in bases if b in home][:1] or ([""] if "" in bases else [])
        prot = sorted((p for p in prots if p in home and shelf[p]["g"] >= GRAMS[p] * E.ENOUGH * rules.people / 2), key=lambda p: (-E.urgency(E.days_left(shelf[p], on)), prots.index(p)))[:2] or ([] if must else [""])
        sauce = [s for s in sauces if s in home and shelf[s]["g"] >= GRAMS[s] * E.ENOUGH * rules.people / 2][:1] if sauces else [""]
        for b in base:
            for p in prot:
                for s in sauce:
                    veg = sorted((v for v in pool if v in home and v not in (b, p, s)), key=rank)
                    for n in range(most, least - 1, -1):  # as many vegetables as there is enough of
                        pick = [v for v in veg if shelf[v]["g"] >= portion(v, n) * E.ENOUGH * rules.people / 2][:n]
                        r = build(f"mix.{how}.{b}.{'+'.join(pick)}.{p}.{s}") if len(pick) == n else None
                        if r and E.resolve(r, shelf, E.replace(rules, mode="have", max_minutes=999, max_level=3, cuisines=frozenset()), on):
                            out[r.id] = r
                            break
    return out
