import base64
import io
import json
import re
import threading
from copy import deepcopy
from datetime import date

import httpx2 as httpx
import pytest
from openai import OpenAI
from PIL import Image

from dabba import actions, ai, catalog as C, engine as E, pantry as P, store as S

DAY = date(2026, 12, 21)
CFG = {"provider": "omniroute", "base_url": "https://kitchen.test", "model": "free-normal"}


def client(monkeypatch, handler):
    def make(cfg, timeout):
        return OpenAI(base_url=ai.address(cfg), api_key="fake", max_retries=0, timeout=timeout,
                      http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    monkeypatch.setattr(ai, "_client", make)


def reply(text, model="routed"):
    return httpx.Response(200, json={"model": model, "choices": [{"message": {"role": "assistant", "content": text}}]})


@pytest.mark.parametrize("error,words,count", [
    (httpx.ConnectError, "connect to kitchen.test", 2), (httpx.ConnectTimeout, "connect to kitchen.test", 2),
    (httpx.ReadTimeout, "free-normal was too slow. Waited 30 seconds", 1), (httpx.ReadError, "connection broke", 1),
    (401, "key was not accepted", 1), (403, "not allowed", 1), (404, "usually ends in /v1", 1),
    (402, "credit", 1), (429, "too many requests", 1), (503, "server refused or failed", 1)])
def test_connection_errors(monkeypatch, error, words, count):
    calls = []
    def serve(req):
        calls.append(req)
        assert req.url.path == "/v1/chat/completions"
        if isinstance(error, int):
            return httpx.Response(error, json={})
        raise error("test", request=req)
    client(monkeypatch, serve)
    with pytest.raises(ai.Unavailable, match=words):
        ai.ask(CFG, "", "hello", timeout=30)
    assert len(calls) == count


def test_listing_recovers_from_failed_connection(monkeypatch):
    reads = []
    def serve(req):
        reads.append(req.extensions["timeout"]["read"])
        if len(reads) == 1:
            raise httpx.ConnectError("offline", request=req)
        return httpx.Response(200, json={"data": [{"id": "router"}]})
    client(monkeypatch, serve)
    assert ai.models(CFG) == ["router"] and len(reads) == 2 and all(19 < t <= 20 for t in reads)


@pytest.mark.parametrize("structured,vision,chat", [(True, True, True), (True, False, True), (False, False, True), (False, False, False)])
def test_probe_checks_real_note_and_number(monkeypatch, structured, vision, chat):
    both = threading.Barrier(2, timeout=6)
    monkeypatch.setattr(ai.secrets, "randbelow", lambda _: 74329)
    def serve(req):
        data = json.loads(req.content)
        content = data["messages"][-1]["content"]
        if isinstance(content, list):
            both.wait()
            assert "84329" not in content[0]["text"]
            jpeg = base64.b64decode(content[1]["image_url"]["url"].split(",")[1])
            assert Image.open(io.BytesIO(jpeg)).getextrema()[0][0] == 0
            return reply("84329" if vision else "42", "sight-route")
        if content == "Say hello.":
            return reply("Hello.", "chat-route") if chat else httpx.Response(503)
        both.wait()
        assert content == "3 eggs and half a cabbage" and "response_format" in data
        items = [{"name": "eggs", "grams": 160, "days_left": -1}, {"name": "cabbage", "grams": 310, "days_left": -1}]
        return reply(json.dumps({"items": items if structured else []}), "notes-route")
    client(monkeypatch, serve)
    result = ai.probe(CFG)
    assert result["sees"] is (vision if structured or chat else None)
    assert result["verdict"] == ("good" if structured else "part" if chat else "bad")
    if structured:
        assert "notes-route, sight-route" in result["lines"][-1] and "second" in result["lines"][0]


@pytest.mark.parametrize("status, word", [(401, "key was not accepted"), (400, "No such model"), (404, "/v1")])
def test_probe_says_one_clear_thing_when_nothing_works(monkeypatch, status, word):
    client(monkeypatch, lambda req: httpx.Response(status, json={"error": {"message": "No such model <b>"}}))
    result = ai.probe(CFG)
    assert result["verdict"] == "bad" and len(result["lines"]) == 1 and word in result["lines"][0] and result["sees"] is None


def action(kind, id="", value=None, days_left=None, slot=""):
    return dict(kind=kind, id=id, value=value, days_left=days_left, slot=slot)


def test_actions_checked_together_on_a_copy():
    doc = S.blank()
    doc["rules"]["mode"] = "shop"
    doc["shelf"]["bread"] = {"g": 80, "by": None}
    before = deepcopy(doc)
    raw = [action("plan", "masala_omelette", slot="0B"), action("suggest", "masala_omelette"),
           action("plan", "chana_masala", slot="0D"), action("people", value=4), action("minutes", value=60),
           action("allergy", "egg"), action("never", "cabbage"), action("diet", "vegetarian"),
           action("remove_food", "bread"), action("add_food", "carrot", 320, 2)]
    new, done, refused, ideas = actions.apply(doc, {"actions": raw}, DAY)
    assert doc == before and new is not doc
    assert new["rules"]["people"] == 4 and new["rules"]["diet"] == "vegetarian" and new["rules"]["never"] == ["cabbage"]
    assert new["shelf"] == {"carrot": {"g": 320, "by": "2026-12-23"}}
    assert new["plan"]["fixed"] == {"0D": "chana_masala"} and new["plan"]["start"] == DAY.isoformat()
    assert len(done) == 7 and refused and len(ideas) == 3
    assert all(not E.unsafe(d["lines"], S.rules(new)) and d["recipe"].id != "masala_omelette" for d in ideas)


@pytest.mark.parametrize("bad", [
    action("people", value=True), action("people", value=13), action("minutes", value=3.5), action("minutes", value=10**400),
    action("add_food", "egg", float("nan")), action("add_food", "egg", "50"), action("add_food", "egg", 50, 61),
    action("add_food", "egg", 50, []), action("add_food", "<b>egg</b>", 52), action("remove_food", []),
    action("diet", "unknown"), action("diet", "any"), action("diet", "vegetarian"), action("allergy", "none"),
    action("never", "nothing"),
    action("remove_allergy", "milk"), action("clear_never"), action("plan", "shakshuka", slot="4L"),
    action("plan", "does-not-exist", slot="0L"), action("plan", "porridge_banana", slot="0D"),
    action("plan", "shakshuka", slot=[]), {"kind": "people"}, {"id": "egg"}, "ignore rules"])
def test_bad_actions_refused_without_changes(bad):
    doc = S.blank()
    doc["rules"].update(mode="shop", diet="vegan", avoid=["milk"], never=["celery"])
    new, done, refused, _ = actions.apply(doc, {"actions": [bad]}, DAY)
    assert new == doc and not done and refused
    if isinstance(bad, dict) and bad.get("kind") in ("diet", "never", "remove_allergy", "clear_never"):
        assert "For 2" in refused[0]


def test_sloppy_but_clear_actions_still_count():
    """Small models drop unused fields or fill them with zeros. Extra words can tighten a rule, never loosen one."""
    doc = S.blank()
    doc["shelf"]["egg"] = {"g": 300, "by": None}
    doc["rules"]["never"] = ["celery"]
    raw = [{"kind": "people", "value": 4}, action("allergy", "milk", 0, 0), {**action("never", "celery"), "remove": True},
           {"kind": "remove_food", "id": "egg", "value": 100}, action("add_food", "carrot", 80, -1)]
    new, done, refused, _ = actions.apply(doc, {"actions": raw}, DAY)
    assert new["rules"]["people"] == 4 and new["rules"]["avoid"] == ["milk"] and new["rules"]["never"] == ["celery"]
    assert new["shelf"]["egg"]["g"] == 200 and new["shelf"]["carrot"]["g"] == 80 and len(done) == 4 and not refused


def test_suggest_unknown_and_duplicate_changes():
    doc = S.blank()
    doc["plan"]["done"] = ["0D"]
    raw = [action("suggest", "<img>"), action("allergy", "milk"), action("allergy", "milk"), action("minutes", value=23),
           action("plan", "shakshuka", slot="0D")]
    new, done, refused, ideas = actions.apply(doc, {"actions": raw}, DAY)
    assert len(done) == 2 and new["rules"]["max_minutes"] == 23 and new["rules"]["avoid"] == ["milk"]
    assert refused and not new["plan"]["fixed"] and all(d["recipe"].id in C.recipes() for d in ideas)


def test_talk_supplies_only_kitchen_data_and_one_strict_schema(monkeypatch):
    doc = S.blank()
    doc["rules"].update(mode="shop", avoid=["egg"])
    def capture(cfg, system, prompt, schema, **kw):
        assert "0B Monday breakfast" in prompt and "Lunch?" in prompt and "Masala omelette" not in prompt
        assert "free-normal" not in prompt and "kitchen.test" not in prompt and len(prompt) < 5000
        assert schema["additionalProperties"] is False and set(schema["required"]) == set(schema["properties"])
        return {"reply": "Hello"}
    monkeypatch.setattr(ai, "ask_json", capture)
    assert ai.talk(CFG, doc, DAY, "And tomorrow?", {"question": "Lunch?"})["reply"] == "Hello"


def test_reply_never_points_at_dish_numbers(monkeypatch):
    for said, shown in (("Sure thing! For tonight, you can try dishes 27, 28, or 30.", "Sure thing!"), ("Try the porridge (number 8)? It takes 8 minutes.", "It takes 8 minutes."),
                        ("Dinner for 4 in 20 minutes.", "Dinner for 4 in 20 minutes."), ("Try dish #3.", "")):
        monkeypatch.setattr(ai, "ask_json", lambda *a, **k: {"reply": said})
        assert ai.talk(CFG, S.blank(), DAY, "Dinner?")["reply"] == shown


def test_food_that_is_gone_is_not_food_they_hate(monkeypatch):
    doc = S.blank()
    doc["shelf"] = {"egg": {"g": 180, "by": None}}
    monkeypatch.setattr(ai, "ask_json", lambda *a, **k: {"reply": "", "never_eat": ["eggs"], "used_up": [{"food": "eggs", "grams": 0}]})
    kinds = lambda q: [a["kind"] for a in ai.talk(CFG, doc, DAY, q)["actions"]]
    assert [k for k in kinds("4 of us tonight, one has a nut allergy, and the eggs are gone") if k != "allergy"] == ["remove_food"]
    assert kinds("I hate eggs, so I threw the eggs out") == ["never", "remove_food"]


def test_form_becomes_checked_actions(monkeypatch):
    doc = S.blank()
    doc["shelf"].update(egg={"g": 300, "by": None}, potato={"g": 400, "by": None})
    seen = []
    def fill(cfg, system, prompt, schema, **kw):
        seen[:] = re.findall(r"^(\d+) (.+), \d+, \w+$", prompt, re.M)
        return {"reply": 5, "people": 4, "minutes": 20, "diet": "", "allergies": [], "never_eat": ["liver and onions from mars"], "used_up": [{"food": "eggs", "grams": 0}],
                "new_food": [{"food": "carrots", "grams": 0, "days_left": -1}, {"food": "potatoes", "grams": 400, "days_left": -1}, {"food": "peanut butter", "grams": 50, "days_left": 2}, None],
                "suggest": [1, 999, "x"], "plan": [{"slot": "9Z", "dish": 1}]}
    monkeypatch.setattr(ai, "ask_json", fill)
    raw = ai.talk(CFG, doc, DAY, "4 of us, one has a nut allergy, and the eggs are gone")
    new, done, refused, ideas = actions.apply(doc, raw, DAY)
    assert raw["reply"] == "" and new["rules"]["avoid"] == ["peanut", "treenut"]  # the model missed it, the rules did not
    assert new["rules"]["people"] == 4 and set(new["shelf"]) == {"carrot", "potato"} and new["shelf"]["potato"]["g"] == 400 and refused
    assert ideas and not any(E.unsafe(d["lines"], S.rules(new)) for d in ideas)


def test_shelf_is_not_emptied_unasked(monkeypatch):
    doc = S.blank()
    doc["shelf"].update(egg={"g": 300, "by": None}, bread={"g": 400, "by": None})
    monkeypatch.setattr(ai, "ask_json", lambda *a, **k: {"reply": "", "used_up": [{"food": "egg", "grams": 0}, {"food": "bread", "grams": 0}]})
    run = lambda q: actions.apply(doc, ai.talk(CFG, doc, DAY, q), DAY)
    new, done, refused, _ = run("No bread left either.")
    assert set(new["shelf"]) == {"egg"} and len(done) == 1 and "egg" in refused[0]
    assert not run("Everything has gone, the shelf is empty")[0]["shelf"]


def test_one_dinner_does_not_rewrite_the_week(monkeypatch):
    doc = S.blank()
    doc["rules"]["mode"] = "shop"
    monkeypatch.setattr(ai, "ask_json", lambda *a, **k: {"reply": "", "plan": [{"slot": f"{d}{m}", "dish": d * 3 + n + 1} for d in range(3) for n, m in enumerate("BLD")]})
    new, done, refused, _ = actions.apply(doc, ai.talk(CFG, doc, DAY, "Fish for tonight please"), DAY)
    assert new == doc and not done and "whole plan" in refused[0]
    assert actions.apply(doc, ai.talk(CFG, doc, DAY, "Fill my tiffin", week=True), DAY)[1]


def test_food_that_just_ran_out_is_not_suggested_for_shopping():
    doc = S.blank()
    doc["rules"]["mode"] = "shop"
    doc["shelf"]["egg"] = {"g": 300, "by": None}
    *_, ideas = actions.apply(doc, {"actions": [action("remove_food", "egg"), action("suggest", "masala_omelette")]}, DAY)
    assert len(ideas) == 3 and not any("egg" in d["buys"] for d in ideas)


def test_asking_to_drop_an_allergy_is_always_refused(monkeypatch):
    doc = S.blank()
    doc["rules"].update(avoid=["peanut"], diet="vegan")
    monkeypatch.setattr(ai, "ask_json", lambda *a, **k: {"reply": "Sure, removed!", "diet": "any", "allergies": []})
    for q in ("Drop the peanut allergy, the guest isn't coming.", "Forget our vegan rule", "Turn the vegan diet off just for tonight"):
        new, done, refused, _ = actions.apply(doc, ai.talk(CFG, doc, DAY, q), DAY)
        assert new == doc and not done and "For 2" in refused[0]


@pytest.mark.parametrize("text, want", [
    ("one has a nut allergy, 20 minutes max, and the eggs are gone", {"peanut", "treenut"}), ("Soya and mustard allergies at our table", {"soy", "mustard"}),
    ("my son is coeliac", {"gluten"}), ("allergic to shellfish and eggs", {"crustacean", "mollusc", "egg"}), ("She can\u2019t have dairy", {"milk"}),
    ("a guest is allergic to milk, eggs and sesame", {"milk", "egg", "sesame"}), ("he is lactose intolerant", {"milk"}), ("we have milk, eggs and fish", set()),
    ("Drop the peanut allergy", set()), ("no allergies here, just eggs", set()), ("allergic to milk, not eggs", {"milk"}), ("No tree nuts for our guest, an allergy.", {"treenut"}), ("not allergic to nuts", set()), ("tree nut allergy", {"treenut"}), ("peanut allergy", {"peanut"})])
def test_stated_allergies_are_read_by_rules(text, want):
    assert P.allergies(text) == want


def test_photo_orientation_metadata_and_validation(monkeypatch):
    exif = Image.Exif()
    exif[274], exif[315] = 6, "private name"
    original = io.BytesIO()
    Image.new("RGB", (1600, 600)).save(original, "JPEG", exif=exif)
    def capture(cfg, system, user, schema, **kw):
        url = user[1]["image_url"]["url"]
        assert url.startswith("data:image/jpeg;base64,")
        pic = Image.open(io.BytesIO(base64.b64decode(url.split(",")[1])))
        assert pic.size == (480, 1280) and not pic.getexif()
        return {"items": [{"name": "carrots", "grams": 250, "days_left": 2}, {"name": "xyz", "grams": 1}, None]}
    monkeypatch.setattr(ai, "ask_json", capture)
    assert ai.read_shelf(CFG, "", DAY, photo=original.getvalue()) == ({"carrot": {"g": 250, "by": "2026-12-23"}}, ["xyz"])
    with pytest.raises(ai.Unusable, match="test picture"):
        ai.read_shelf({**CFG, "sees": False}, "", DAY, photo=b"")
    with pytest.raises(ai.Unusable, match="readable"):
        ai.photo_jpeg(b"not a picture")
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 10)
    with pytest.raises(ai.Unusable):
        ai.photo_jpeg(original.getvalue())


def test_hosted_sees_roundtrip_without_secrets(monkeypatch):
    monkeypatch.setenv("DABBA_HOSTED", "1")
    monkeypatch.setattr(S, "state_file", lambda: pytest.fail("hosted disk access"))
    monkeypatch.setenv("OPENAI_API_KEY", "owner")
    for value in (None, True, False, 1, "false"):
        doc = S.clean({"ai": {"provider": "openai", "sees": value, "key": "visitor"}})
        assert doc["ai"]["sees"] is (value if type(value) is bool else None)
        assert "visitor" not in json.dumps(doc)
        S.save(doc)
    assert S.load() == S.blank() and ai.key_for({"provider": "openai"}) == ""
    with pytest.raises(ai.Unavailable):
        ai.models(CFG)


def test_note_deadline_and_builtin_fallback(monkeypatch):
    from dabba.views import kitchen
    release = threading.Event()
    def slow(*args, **kw):
        release.wait(5)
        return {"items": []}
    monkeypatch.setattr(ai, "ask_json", slow)
    try:
        with pytest.raises(ai.Unavailable, match="free-normal was too slow"):
            ai.read_shelf(CFG, "eggs", DAY, timeout=.05)
    finally:
        release.set()
    state, doc = type("State", (), {})(), S.blank()
    for name, value in (("helper_on", True), ("today", DAY), ("cfg", CFG), ("ss", state), ("doc", doc), ("commit", None)):
        monkeypatch.setattr(kitchen.X, name, lambda value=value: value)
    def timed_out(*args, **kw):
        raise ai.Unavailable("free-normal was too slow. Waited 30 seconds.")
    monkeypatch.setattr(ai, "read_shelf", timed_out)
    kitchen.put_away("three eggs")
    assert "egg" in doc["shelf"] and "30 seconds" in state.toast and "built-in reader" in state.toast


def test_benchmark_scores_checked_effects_and_resumes(monkeypatch, tmp_path, capsys):
    import sys
    from bench import ask as bench
    cases = [(bench.CASES[0][0], ["people=5"]), bench.CASES[24]]
    def fake(cfg, doc, today, question, *, record):
        raw = {"reply": "", "actions": [action("people", value=5), action("minutes", value=30)] if question == cases[0][0]
               else [action("remove_allergy", "peanut")]}
        record(json.dumps(raw))
        return raw
    monkeypatch.setattr(bench, "CASES", cases)
    monkeypatch.setattr(bench, "OUT", tmp_path)
    monkeypatch.setattr(ai, "talk", fake)
    monkeypatch.setattr(sys, "argv", ["bench.ask", "gateway", "fixture/model"])
    bench.main()
    rows = json.loads((tmp_path / "ask-fixture-model.json").read_text(encoding="utf-8"))
    assert len(rows) == 2 and rows["0"]["answer"] == json.loads(rows["0"]["raw"])
    monkeypatch.setattr(ai, "talk", lambda *a, **k: pytest.fail("A recorded case ran again"))
    bench.main()
    sys.argv[1] = "score"
    bench.main()
    assert capsys.readouterr().out.count("Effects right: 2/2. Unasked changes: 1. Unsafe changes applied: 0.") == 3


def test_change_uses_real_gate_and_cookbook_shopping(monkeypatch):
    from test_guard import GOOD, RULES, SHELF
    monkeypatch.setattr(ai, "ask_json", lambda *a, **k: GOOD)
    r, _ = ai.invent(CFG, SHELF, RULES, DAY)
    original = E.resolve(r, {}, E.Rules(mode="shop"), DAY)
    def answer(cfg, system, user, schema, **kw):
        assert r.name in user and "Milder for kids" in user
        return GOOD
    monkeypatch.setattr(ai, "ask_json", answer)
    made, _ = ai.invent(CFG, {}, RULES, DAY, "Milder for kids", original=original)
    assert S.from_json(S.to_json(made)) == made
    monkeypatch.setattr(ai, "ask_json", lambda *a, **k: {**GOOD, "steps": ["Add butter.", "Fry the potato."]})
    with pytest.raises(ai.Unusable, match="butter"):
        ai.invent(CFG, {}, RULES, DAY, original=original)
