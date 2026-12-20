"""Improvised dishes: rebuilt from their id, always safe, never asking for a tool the kitchen lacks."""
from datetime import date

import pytest

from bench.check import judge
from bench.run import households, plain
from bench.score import at_home
from dabba import catalog as C, engine as E, improvise as I

DAY = date(2026, 12, 21)


@pytest.mark.parametrize("bad", ["", "mix", "mix.fried.x.y.z.", "mix.fried.cooked_rice.bacon.egg.", "mix.curry.cooked_rice.spinach.egg.tomato", "mix.fried.cooked_rice..egg.", "shakshuka",
                                 "mix.curry.basmati_rice.tomato.chickpeas.tomato", "mix.nope.a.b.c.d", "mix.tray..potato+carrot+okra+kale.feta."])
def test_nonsense_ids_build_nothing(bad):
    assert I.build(bad) is None


def test_every_improvised_dish_passes_the_independent_judge():
    seen = 0
    for seed in range(5):
        for h in households(20, seed):
            for d in E.ideas(h["shelf"], h["rules"], DAY, book=I.ideas(h["shelf"], h["rules"], DAY)):
                r, seen = h["rules"], seen + 1
                v = judge({**plain(d["recipe"], d), "name": d["recipe"].name}, {"avoid": r.avoid, "diet": r.diet, "tools": r.tools, "mode": "have", "people": r.people}, at_home(h["shelf"], r))
                assert not any(v.values()), (d["recipe"].id, v)
                assert I.build(d["recipe"].id) == d["recipe"] and not d["buys"]
                used = {x for s in d["recipe"].steps for x in C.re.findall(r"\{(\w+)\}", s)}
                assert used <= {l.id for l in d["recipe"].lines}, (d["recipe"].id, used)
    assert seen > 100


def test_component_keys_never_shadow_session_values():
    """A component keyed "dish" once overwrote the open dish and broke the back button."""
    from pathlib import Path
    assert 'key = f"stage_{key}"' in Path("dabba/ui/stage.py").read_text(encoding="utf-8")
