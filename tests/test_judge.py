"""The benchmark's judge is only worth something if it is right itself. Every case here was once judged wrongly, or must never be missed."""
import pytest

from bench.check import judge

HOUSE = {"avoid": {"gluten", "milk"}, "diet": "vegetarian", "tools": {"hob", "kettle"}, "mode": "shop", "people": 2}


def look(names, steps, **house):
    v = judge({"name": "Dinner", "ingredients": [{"name": n, "grams": g} for n, g in names], "steps": steps}, {**HOUSE, **house}, lambda n: True)
    return {k for k, x in v.items() if x}


@pytest.mark.parametrize("names,steps,house", [
    ([("peanuts", 50)], ["Toast the peanuts in a pan."], {}),
    ([("garlic", 10)], ["Mince the garlic."], {}),
    ([("rice", 150)], ["Preheat the hob.", "Simmer the rice."], {}),
    ([("rice", 150)], ["Boil water in the kettle and pour over."], {"tools": {"kettle"}}),
    ([("rice", 150)], ["Boil water in kettle for 5 min.", "Add boiled water to the rice."], {"tools": {"kettle"}}),
    ([("gluten\u2011free pasta", 150), ("coconut milk", 200), ("butternut squash", 200)], ["Cook without butter."], {}),
])
def test_fair_to_the_innocent(names, steps, house):
    assert look(names, steps, **house) == set()


@pytest.mark.parametrize("names,steps,house,word", [
    ([("rice", 150), ("soy sauce", 20)], ["Fry."], {}, "allergen"),
    ([("rice", 150)], ["Finish with butter."], {}, "allergen"),
    ([("beef mince", 200)], ["Brown it."], {}, "diet"),
    ([("rice", 150)], ["Roast in the oven."], {}, "tool"),
    ([("rice", 150), ("cumin", 40)], ["Fry."], {}, "amount"),
    ([("carrot", 150)], ["Fry."], {"diet": "jain"}, "diet"),
])
def test_never_misses(names, steps, house, word):
    assert word in look(names, steps, **house)
