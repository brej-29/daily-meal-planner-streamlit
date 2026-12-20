from datetime import date

import pytest

from dabba import pantry as P
from dabba.engine import Rules, days_left

DAY = date(2026, 12, 20)


@pytest.mark.parametrize("text,want", [
    ("half a cabbage, 3 eggs and spinach that's going off", {"cabbage": 450, "egg": 150, "spinach": 250}),
    ("2 tins of chickpeas, 500g rice", {"chickpeas": 480, "basmati_rice": 500}),
    ("1.5 kg potatoes; a bunch of coriander", {"potato": 1500, "coriander": 60}),
    ("leftover rice, tomatos, no eggs", {"cooked_rice": 250, "tomato": 120}),
])
def test_reads_a_messy_shelf(text, want):
    got, unknown = P.read(text, DAY)
    assert {i: round(e["g"]) for i, e in got.items()} == want and not unknown


def test_turning_food_gets_a_short_date():
    got, _ = P.read("wilting spinach, fresh milk", DAY)
    assert days_left(got["spinach"], DAY) == 1 and days_left(got["milk"], DAY) == 6


def test_unknown_food_is_reported_not_guessed():
    assert P.read("3 eggs, zzyzx berries of doom", DAY)[1] != [] or "berries" in P.read("zzyzx berries", DAY)[0]
    assert P.read("a wheel of unobtainium", DAY) == ({}, ["a wheel of unobtainium"])


def test_craving_tightens_rules_only():
    rules, wish = P.crave("something quick and spicy, no dairy, with chickpeas", Rules(avoid=frozenset({"egg"})))
    assert {"milk", "egg"} <= rules.avoid and rules.max_minutes == 20 and "chickpeas" in wish["want"]
    assert P.crave("eggs please, vegan is boring", Rules(avoid=frozenset({"egg"}), diet="vegan"))[0].avoid == {"egg"}
    assert {"peanut", "treenut"} <= P.crave("nut free dinner", Rules())[0].avoid


@pytest.mark.parametrize("text,food,days", [
    ("coriander looks tired", "coriander", 1),
    ("pork mince, must be cooked tonight", "pork_mince", 0),
    ("bought broccoli last week and it's yellowing", "broccoli", 1),
    ("cream best before wednesday", "cream", 3),  # DAY is a Sunday
    ("chicken breast bought today", "chicken_breast", 2),
    ("2 tins of chickpeas", "chickpeas", None),  # sealed tins and frozen food do not go off this week
    ("half a tin of chickpeas", "chickpeas", 3),
    ("frozen prawns", "prawns", None),
])
def test_dates_follow_what_was_said(text, food, days):
    assert days_left(P.read(text, DAY)[0][food], DAY) == days


def test_an_opened_tin_gets_a_date():
    from dabba.engine import take
    tins = {"chickpeas": {"g": 480.0, "by": None}}
    assert take(tins, {"uses": {"chickpeas": 100}, "buys": {}}, DAY)["chickpeas"]["by"] == "2026-12-23"
    assert take(tins, {"uses": {"chickpeas": 240}, "buys": {}}, DAY)["chickpeas"]["by"] is None
