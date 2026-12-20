import json
from copy import deepcopy

import streamlit as st
from streamlit.testing.v1 import AppTest

from dabba import ai
from dabba.config import ROOT
from dabba.views import common as X


def button(app, label):
    return next(b for b in app.button if b.label == label)


def test_pages_and_one_click_undo(monkeypatch, tmp_path):
    monkeypatch.setenv("DABBA_HOME", str(tmp_path))
    monkeypatch.setenv("DABBA_HOSTED", "0")
    monkeypatch.setattr(type(st.context), "ip_address", property(lambda _: "127.0.0.1"))
    monkeypatch.setattr(ai, "defaults", lambda: {"provider": "", "base_url": "", "model": "", "key": ""})
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception and button(app, "Connect a helper")
    button(app, "Connect a helper").click().run()
    assert not app.exception and app.selectbox[-1].label == "Where the model runs"
    app.selectbox[-1].select("ollama").run()
    # Streamlit offers no selectbox option until a list is fetched.
    monkeypatch.setattr(ai, "models", lambda cfg: ["fake", "other"])
    button(app, "Find models").click().run()
    next(w for w in app.selectbox if w.label == "Model").select("fake").run()
    monkeypatch.setattr(ai, "probe", lambda cfg: {"verdict": "good", "lines": ["Fake route read both tests."], "sees": True})
    button(app, "Test this model").click().run()
    assert "Fake route read both tests." in [x.value for x in app.success]
    next(w for w in app.selectbox if w.label == "Model").select("other").run()
    assert "Fake route read both tests." not in [x.value for x in app.success]
    button(app, "Use this model").click().run()
    assert not app.exception and app.session_state.doc["ai"]["sees"] is None
    before = deepcopy(app.session_state.doc)
    calls = []
    def talk(cfg, doc, today, q, previous, book, *, week):
        calls.append(previous)
        if q == "Anything else?":
            return {"reply": "That is everything.", "actions": []}
        if "lunch" in q:
            assert week
            return {"reply": "Try this.", "actions": [dict(kind="plan", id="shakshuka", slot="0L", value=None, days_left=None)]}
        return {"reply": "<b>hello</b>", "actions": [
            dict(kind="people", id="", slot="", value=4, days_left=None),
            dict(kind="add_food", id="carrot", slot="", value=220, days_left=2)]}
    monkeypatch.setattr(ai, "talk", talk)
    next(w for w in app.text_area if w.label == "What would you like?").set_value("four people, add carrots")
    button(app, "Ask").click().run()
    assert not app.exception and app.session_state.doc["rules"]["people"] == 4 and "carrot" in app.session_state.doc["shelf"]
    assert app.session_state.exchange["previous"]["reply"] == "<b>hello</b>"  # stage() escapes it
    next(w for w in app.text_area if w.label == "What would you like?").set_value("Anything else?")
    button(app, "Ask").click().run()
    assert calls[1]["question"] == "four people, add carrots" and calls[1]["done"]
    button(app, "Undo last change").click().run()
    assert not app.exception and app.session_state.doc == before
    button(app, "Use an example kitchen").click().run()
    shelf = deepcopy(app.session_state.doc["shelf"])
    def see(cfg, note, today, *, photo):
        assert photo == b"fixture"
        return {"carrot": {"g": 123, "by": None}, "egg": {"g": 250, "by": None}}, []
    monkeypatch.setattr(ai, "read_shelf", see)
    app.file_uploader[0].upload("shelf.jpg", b"fixture", "image/jpeg").run()
    button(app, "Read this photo").click().run()
    assert app.session_state.doc["shelf"] == shelf
    next(w for w in app.checkbox if "egg" in w.label).uncheck().run()
    button(app, "Put selected food on the shelf").click().run()
    assert app.session_state.doc["shelf"] == {**shelf, "carrot": {"g": 123, "by": None}}
    for page in X.PAGES:
        app.session_state.page = page
        app.run()
        assert not app.exception, page
        if page == "tiffin":
            next(w for w in app.text_area if w.label == "What would you like?").set_value("shakshuka for lunch")
            button(app, "Plan meals").click().run()
            assert not app.exception and app.session_state.doc["plan"]["fixed"]["0L"] == "shakshuka"
    app.session_state.dish = "shakshuka"
    app.run()
    assert not app.exception and button(app, "Spicier")
    original = app.session_state.dish
    def adapt(cfg, shelf, rules, day, wish, meal, *, original):
        from dataclasses import replace
        return replace(original["recipe"], id="ai_new_dish", by_ai=True), {"why": "", "claimed_kcal": None, "fixed": []}
    monkeypatch.setattr(ai, "invent", adapt)
    button(app, "Spicier").click().run()
    assert not app.exception and app.session_state.dish == "ai_new_dish"
    button(app, "Back to the original dish").click().run()
    assert not app.exception and app.session_state.dish == original
    assert len(json.loads((tmp_path / "kitchen.json").read_text(encoding="utf-8"))["book"]) == 1
