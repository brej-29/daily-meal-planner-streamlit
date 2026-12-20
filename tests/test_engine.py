import re
from dataclasses import replace
from datetime import date, timedelta

import pytest

from dabba import catalog as C, engine as E

DAY = date(2026, 12, 20)


def shelf(**items):
    return {i: {"g": g, "by": None if d is None else (DAY + timedelta(days=d)).isoformat()} for i, (g, d) in items.items()}


HOME = shelf(cabbage=(450, 2), egg=(300, 12), spinach=(200, 1), tomato=(360, 3), cooked_rice=(400, 1), onion=(330, None), garlic=(40, None),
             red_lentils=(500, None), basmati_rice=(1000, None), soy_sauce=(200, None), cumin=(40, None), turmeric=(30, None), yogurt=(300, 3))


def test_cookbook_is_consistent():
    for r in C.recipes().values():
        ids = {l.id for l in r.lines}
        assert ids <= C.ingredients().keys() and set(r.shown) <= ids, r.id
        named = set(re.findall(r"\{(\w+)\}", " ".join(r.steps)))
        assert named <= ids and ids - named <= {"salt"}, r.id
    assert all(s in C.ingredients() for i in C.ingredients().values() for s in i.swaps)


@pytest.mark.parametrize("diet", C.DIETS)
@pytest.mark.parametrize("allergen", C.ALLERGENS)
def test_no_unsafe_dish_ever_gets_through(diet, allergen):
    rules = E.Rules(avoid=frozenset({allergen}), diet=diet, mode="shop", tools=frozenset(C.TOOLS))
    for d in E.ideas(HOME, rules, DAY):
        assert not E.unsafe(d["lines"], rules), d["recipe"].id


def test_only_what_i_have_never_buys_and_still_finds_dinner():
    found = E.ideas(HOME, E.Rules(mode="have"), DAY)
    assert found and not any(d["buys"] for d in found)


def test_plan_uses_food_about_to_turn_and_never_overdraws():
    p = E.plan(HOME, E.Rules(), DAY, 2)
    assert p["rescued"] > 0 and all(e["g"] > 0 for e in p["left"].values())
    assert p["slots"].keys() and all(g > 0 for g in p["shopping"].values())


def test_expired_food_is_not_counted():
    old = shelf(egg=(300, -1))
    assert E.grams_at_home("egg", old, E.Rules(), DAY) == 0


def test_tools_are_respected():
    none = replace(E.Rules(mode="shop"), tools=frozenset())
    assert all(frozenset() in d["recipe"].tools for d in E.ideas(HOME, none, DAY))
