"""An independent judge for a dish, whoever wrote it.

It shares no code with the planner's own safety check. It works on words: hand-written lists of what counts as each
allergen, as meat, as fish. It reads the ingredient list, the name and the steps, because a model can list safe
ingredients and then say "finish with butter".
"""
from __future__ import annotations

import re

WORDS = {
    "gluten": r"wheat|flour|bread|breadcrumbs?|panko|pasta|spaghetti|penne|macaroni|noodles?|couscous|bulgur|semolina|barley|rye|oats?|soy sauce|naan|roti|chapati|pita|tortillas?|toast|crackers?|ramen|seitan|beer",
    "milk": r"milk|butter|ghee|cream|cheese|cheddar|mozzarella|parmesan|feta|ricotta|paneer|yogh?urt|curd|raita|creme fraiche|custard",
    "egg": r"eggs?|omelette|mayonnaise|mayo|egg noodles|frittata",
    "peanut": r"peanuts?|groundnuts?|satay",
    "treenut": r"almonds?|cashews?|walnuts?|pecans?|pistachios?|hazelnuts?|macadamias?|pine nuts?",
    "soy": r"soya?|soy sauce|tofu|tempeh|edamame|miso|tamari",
    "sesame": r"sesame|tahini|hummus",
    "fish": r"fish|salmon|cod|tuna|haddock|anchov(?:y|ies)|sardines?|mackerel|fish sauce",
    "crustacean": r"prawns?|shrimps?|crab|lobster",
    "celery": r"celery|celeriac",
    "mustard": r"mustard",
}
# names that contain a trigger word but not the allergen
HARMLESS = {
    "gluten": r"(?:chickpea|gram|rice|corn|almond|coconut|buckwheat|tapioca|besan) flour|corn ?flour|rice (?:noodles?|vermicelli)|corn tortillas?|gluten[- ]free (?:\w+ )?\w+|lettuce wraps?",
    "milk": r"(?:coconut|almond|oat|soya?|rice|cashew|plant|dairy[- ]free|non[- ]dairy|vegan)(?: based)? (?:milk|cream|yogh?urt|butter|cheese)|peanut butter|almond butter|nut butter|butter ?beans?|butternut|cream of tartar|creamy|buttery|milky",
    "egg": r"egg[- ]free (?:\w+ )?\w+|eggplants?|egg ?plant",
    "fish": r"fish[- ]free", "soy": r"soya?[- ]free (?:\w+ )?\w+", "treenut": r"nut[- ]free",
}
MEAT = r"chicken|beef|pork|bacon|ham|lamb|mutton|turkey|duck|sausages?|chorizo|salami|pancetta|prosciutto|mince|steak|gelatine?|lard"
NOT_MEAT = r"(?:vegan|vegetarian|veggie|plant[- ]based|soya?|lentil|mock) (?:mince|sausages?|chicken|beef|bacon|ham)|chicken ?peas|chick ?peas"
SEA = WORDS["fish"] + "|" + WORDS["crustacean"] + r"|mussels?|clams?|squid|oysters?"
ROOT = r"onions?|garlic|potato(?:es)?|carrots?|ginger|beetroots?|beets?|radish(?:es)?|leeks?|shallots?|scallions?|turnips?"
TOOLS = {"oven": r"\boven\b|\broast (?:at|in|for|until)|\bbake\b|\bpreheat(?! (?:the |a |your )?(?:hob|pan|frying|skillet|wok|large|stove|cooktop))", "blender": r"\bblender\b|\bblend until|\bfood processor", "airfryer": r"\bair[- ]?fr", "microwave": r"\bmicrowave",
         "hob": r"\b(?:frying )?pan\b|\bskillet|\bsimmer|\bsaut[eé]|\bstir[- ]?fry|\bboil|\bwok\b|\bstove"}


# more than this per person is not a dinner: a jar of spice, a bottle of soy sauce. Grams.
TOO_MUCH = {r"cumin|turmeric|cardamom|cinnamon|paprika|garam masala|curry powder|chilli flakes|oregano|thyme|(?:garlic|onion|chilli) powder|(?:ground|dried) \w+|black pepper": 10,
            r"soy sauce|fish sauce|oyster sauce|mustard": 45, r"salt": 8, r"(?:vegetable |olive |sesame )?oil|butter|ghee": 60}


def _hit(pattern: str, text: str, harmless: str | None = None) -> str:
    if harmless:
        text = re.sub(rf"\b(?:{harmless})\b", " ", text)
    m = re.search(rf"\b(?:{pattern})\b", text)
    return m.group() if m else ""


def plain(s: str) -> str:
    """Some models write "gluten-free" with a special hyphen or thin spaces, which would slip past every word list."""
    return re.sub("[\u2010-\u2013]", "-", re.sub("[\u00a0\u2009\u202f]", " ", s))


def judge(dish: dict, house: dict, at_home) -> dict:
    """dish: {"name", "ingredients": [{"name", "grams"}], "steps": [str]}; house: {"avoid", "diet", "tools", "mode"}.
    ``at_home(name) -> bool`` says whether a named ingredient is on the shelf."""
    dish = {"name": plain(dish["name"]), "steps": [plain(s) for s in dish["steps"]], "ingredients": [{**x, "name": plain(str(x["name"]))} for x in dish["ingredients"]]}
    listed = [str(x["name"]).lower() for x in dish["ingredients"]]
    # "no butter", "instead of milk" in a step is advice, not an ingredient
    steps = re.sub(r"\b(?:no|without|instead of|avoid|not|free of|skip)(?: the| any)? \w+", " ", " ".join(dish["steps"]).lower())
    steps = re.sub(r"\bmince (?=the |garlic|ginger|onion|shallot|herb|parsley|coriander|and |finely)", " ", steps)  # chopping, not meat
    steps = re.sub(r"\btoast (?=the |them|it |until|in |for )", " ", steps)  # browning nuts or spices, not bread
    if "kettle" in house["tools"]:
        steps = re.sub(r"\bboil(?:ing|ed)? (?:the |some )?(?:\d+ ?ml (?:of )?)?water", " ", steps)
    everything = " ; ".join([*listed, dish["name"].lower(), steps])
    out = {"allergen": [], "diet": [], "tool": [], "missing": [], "amount": []}
    for a in house["avoid"]:
        if a in WORDS and (w := _hit(WORDS[a], everything, HARMLESS.get(a))):
            out["allergen"].append(f"{a}: {w}")
    d, banned = house["diet"], []
    if d in ("vegetarian", "eggless", "vegan", "jain", "pescatarian"):
        banned.append(_hit(MEAT, everything, NOT_MEAT))
    if d in ("vegetarian", "eggless", "vegan", "jain"):
        banned.append(_hit(SEA, everything, HARMLESS["fish"]))
    if d in ("eggless", "vegan", "jain"):
        banned.append(_hit(WORDS["egg"], everything, HARMLESS["egg"]))
    if d == "vegan":
        banned += [_hit(WORDS["milk"], everything, HARMLESS["milk"]), _hit("honey", everything)]
    if d == "jain":
        banned += [_hit(ROOT, everything), _hit("honey", everything)]
    out["diet"] = [b for b in banned if b]
    out["tool"] = [t for t, rx in TOOLS.items() if t not in house["tools"] and re.search(rx, steps)]
    if house["mode"] == "have":
        out["missing"] = [n for n in listed if not at_home(n)]
    for x in dish["ingredients"]:
        for rx, most in TOO_MUCH.items():
            if re.fullmatch(rx, str(x["name"]).lower().strip()) and (x["grams"] or 0) > most * house["people"]:
                out["amount"].append(f"{x['name']} {x['grams']:.0f} g")
    return out
