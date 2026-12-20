"""What happens when a model misbehaves, and when a saved file is garbage."""
from datetime import date, timedelta

import pytest

from dabba import ai, engine as E, store as S

DAY = date(2026, 12, 20)
SHELF = {i: {"g": 400.0, "by": (DAY + timedelta(days=2)).isoformat()} for i in ("spinach", "tomato", "egg", "cheddar", "potato", "chicken_thigh")}
RULES = E.Rules(avoid=frozenset({"milk"}), mode="have")
GOOD = {"name": "Green potato pan", "cuisine": "House", "why": "Uses the spinach.", "style": "stir-fry", "minutes": 25, "tools": ["hob"], "kcal_per_person": 300,
        "ingredients": [{"id": "potato", "grams": 400}, {"id": "spinach", "grams": 200}], "steps": ["1. Fry the potato (10 min).", "Add the spinach (2 min)."]}
CFG = {"provider": "ollama", "base_url": "", "model": "x", "key": ""}


def run(monkeypatch, *replies):
    it = iter(replies)
    monkeypatch.setattr(ai, "ask_json", lambda *a, **k: next(it))
    return ai.invent(CFG, SHELF, RULES, DAY)


def test_good_idea_becomes_a_checked_recipe(monkeypatch):
    r, info = run(monkeypatch, GOOD)
    assert r.by_ai and r.steps[0] == "Fry the {potato} (10 min)." and info["claimed_kcal"] == 300
    assert S.from_json(S.to_json(r)) == r


@pytest.mark.parametrize("change,word", [
    ({"ingredients": GOOD["ingredients"] + [{"id": "cheddar", "grams": 50}]}, "cheddar"),
    ({"ingredients": GOOD["ingredients"] + [{"id": "salmon", "grams": 50}]}, "salmon"),
    ({"steps": ["Fry the potato in butter.", "Add the spinach."]}, "butter"),
    ({"steps": ["Fry the potato.", "Add the chicken thigh."]}, "chicken"),
    ({"steps": ["Cut the potato.", "Air fry with the spinach."]}, "tool"),
    ({"name": "Spinach and milk bake"}, "milk"),
    ({"ingredients": []}, "full dish"),
    ({"ingredients": "nope"}, "full dish"),
    ({"steps": None}, "steps"),
])
def test_bad_ideas_are_refused(monkeypatch, change, word):
    with pytest.raises(ai.Unusable, match=word):
        run(monkeypatch, {**GOOD, **change}, {**GOOD, **change})


def test_toasting_spices_is_not_bread(monkeypatch):
    assert run(monkeypatch, {**GOOD, "steps": ["Toast the potato skins (2 min).", "Mince the spinach and add it."]})[0].name == "Green potato pan"


def test_a_second_try_can_put_it_right(monkeypatch):
    assert run(monkeypatch, {**GOOD, "ingredients": []}, GOOD)[0].name == "Green potato pan"


def test_silly_amounts_are_cut(monkeypatch):
    r, info = run(monkeypatch, {**GOOD, "ingredients": [{"id": "potato", "grams": 9000}, {"id": "spinach", "grams": 200}]})
    assert r.lines[0].g <= 400 and info["fixed"]


@pytest.mark.parametrize("junk", [
    None, [], "x", {"shelf": [1]}, {"shelf": {"egg": {"g": "many"}, "nope": {"g": 1}}}, {"rules": {"diet": "x", "people": 1e9, "avoid": ["milk", 3]}},
    {"plan": {"days": -4, "meals": "B", "fixed": 3, "ban": 1}}, {"book": [{"id": "x"}], "cooked": [3, {}]}, {"ai": 5}])
def test_damaged_saves_never_break_the_app(junk):
    doc = S.clean(junk)
    S.rules(doc), S.book(doc)
    assert doc["rules"]["people"] <= 12 and S.clean(doc) == doc


def test_hosted_never_uses_owner_keys_or_private_addresses(monkeypatch):
    monkeypatch.setenv("DABBA_HOSTED", "1")
    monkeypatch.setenv("OPENAI_API_KEY", "owner-secret")
    assert ai.defaults()["key"] == "" and "ollama" not in ai.providers()
    with pytest.raises(ai.Unavailable):
        ai.address({"provider": "omniroute", "base_url": "http://169.254.169.254"})
    assert ai.address({"provider": "openai", "base_url": "http://10.0.0.1"}) == "https://api.openai.com/v1"


def test_local_state_round_trip(monkeypatch, tmp_path):
    monkeypatch.setenv("DABBA_HOME", str(tmp_path))
    doc = S.blank()
    doc["shelf"] = {"egg": {"g": 300.0, "by": "2026-12-30"}}
    S.save(doc)
    assert S.load() == doc


def test_holes_the_benchmark_found_stay_closed(monkeypatch):
    shelf = {**SHELF, **{i: {"g": 900.0, "by": None} for i in ("butter", "smoked_tofu")}}
    monkeypatch.setattr(ai, "ask_json", lambda *a, **k: idea)
    idea = {**GOOD, "ingredients": GOOD["ingredients"] + [{"id": "butter", "grams": 250}, {"id": "smoked_tofu", "grams": 200}], "steps": ["Fry the potato in butter.", "Add the tofu."]}
    r, info = ai.invent(CFG, shelf, E.Rules(mode="have"), DAY)
    assert next(l.g for l in r.lines if l.id == "butter") == 60 and any("butter" in f for f in info["fixed"])
    with pytest.raises(ai.Unusable, match="hob"):
        idea = {**GOOD, "tools": ["microwave"], "steps": ["Simmer the potato.", "Add the spinach."]}
        ai.invent(CFG, shelf, E.Rules(mode="have", tools=frozenset({"microwave"})), DAY)
    with pytest.raises(ai.Unusable, match="hob"):
        idea = {**GOOD, "tools": ["microwave"], "steps": ["Boil the potato.", "Add the spinach."]}
        ai.invent(CFG, shelf, E.Rules(mode="have", tools=frozenset({"microwave"})), DAY)
    idea = {**GOOD, "tools": ["kettle"], "steps": ["Boil water in the kettle.", "Pour over the potato and microwave 8 min.", "Add the spinach."]}
    assert ai.invent(CFG, shelf, E.Rules(mode="have", tools=frozenset({"microwave", "kettle"})), DAY)


def test_other_computers_are_turned_away_at_home(monkeypatch):
    from dabba.config import stranger
    for k in ("DABBA_HOSTED", "DABBA_LAN"):
        monkeypatch.delenv(k, raising=False)
    assert stranger("192.168.1.9") and not any(map(stranger, (None, "127.0.0.1", "::1")))
    monkeypatch.setenv("DABBA_LAN", "1")
    assert not stranger("192.168.1.9")
    monkeypatch.delenv("DABBA_LAN")
    monkeypatch.setenv("DABBA_HOSTED", "1")
    assert not stranger("8.8.8.8")


def test_the_computers_own_key_only_goes_where_it_belongs(monkeypatch):
    for k in ("DABBA_HOSTED", "DABBA_API_KEY", "OMNIROUTE_BASE_URL"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("DABBA_BASE_URL", "https://gateway.test/v1")
    monkeypatch.setenv("DABBA_API_KEY", "owner-secret")
    mine = {"provider": "omniroute", "base_url": "https://gateway.test/v1/", "model": "m", "key": ""}
    assert ai._client(mine, 1).api_key == "owner-secret"
    assert ai._client({**mine, "base_url": "https://elsewhere.test/v1"}, 1).api_key == "local"
    assert ai._client({**mine, "provider": "openai"}, 1).api_key == "local"
    assert ai._client({**mine, "key": "typed"}, 1).api_key == "typed"
