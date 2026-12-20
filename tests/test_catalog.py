"""The data is the product: no food without nutrition, no dish with impossible numbers, nothing dangling."""
import re

from dabba import catalog as C


def test_every_food_has_a_traceable_usda_entry():
    for i in C.ingredients().values():
        if i.id != "water":
            assert i.usda and i.fdc, i.id
        assert i.id in ("water", "salt", "baking_powder") or i.kcal > 0, i.id
        assert i.kcal <= 905 and i.protein + i.fat + i.carbs <= 102, i.id
        if i.id == "baking_powder":
            continue
        # 4 kcal a gram for protein and carbohydrate, 9 for fat, about 2 for fibre: USDA energy must be in that neighbourhood
        assert abs(4 * i.protein + 9 * i.fat + 4 * (i.carbs - i.fibre) + 2 * i.fibre - i.kcal) <= max(45, .35 * i.kcal), (i.id, i.kcal)
        assert all(s in C.ingredients() for s in i.swaps), i.id


def test_dishes_are_plausible_as_written():
    for r in C.recipes().values():
        kcal = sum(C.get(l.id).kcal * l.g / 100 for l in r.lines) / 2
        low, high = (60, 600) if r.meals == ("S",) else (100, 1150)
        assert low <= kcal <= high, (r.id, round(kcal))
        assert all(i in {l.id for l in r.lines} for i in r.shown), r.id
        assert set(re.findall(r"\{(\w+)\}", " ".join(r.steps))) == {l.id for l in r.lines}, (r.id, {l.id for l in r.lines} - set(re.findall(r"\{(\w+)\}", " ".join(r.steps))))
