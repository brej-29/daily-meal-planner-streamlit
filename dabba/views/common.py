"""Session state, click handling, the masthead, the house rules and the dialogs."""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import date, timedelta

import streamlit as st

from .. import actions, ai
from .. import catalog as C
from .. import engine as E
from .. import improvise as I
from .. import pantry as P
from .. import store as S
from ..config import hosted
from ..ui import parts
from ..ui.stage import browser_memory, e, stage

PAGES = {"kitchen": "Kitchen", "tiffin": "Tiffin", "cookbook": "Cookbook", "why": "Why"}
EXAMPLE = ("half a cabbage, spinach that's going off, 6 eggs, 3 tomatoes going soft, leftover rice, a tub of yogurt with 3 days left, "
           "onions, garlic, ginger, 2 carrots, 500g red lentils, basmati rice, a tin of chickpeas, soy sauce, cumin, turmeric, chilli flakes, butter, bread, 2 bananas, oats")


def ss():
    return st.session_state


def today() -> date:
    return date.today()


def doc() -> dict:
    return ss().doc


def rules() -> E.Rules:
    return S.rules(doc())


def book() -> dict:
    """The cookbook, plus what can be improvised from this shelf, plus any improvised dish already planned or open."""
    d = doc()
    kept = [x for x in (*d["plan"]["fixed"].values(), *ss().get("exchange", {}).get("ids", []), ss().get("dish")) if x and x.startswith("mix.")]
    return {**S.book(d), **I.ideas(d["shelf"], rules(), today()), **{x: r for x in kept if (r := I.build(x))}}


def start() -> None:
    """Load this person's kitchen once per session."""
    s = ss()
    if "doc" not in s:
        s.doc, s.page, s.dish, s.slot = S.load(), "kitchen", None, None
        s.ai_key = ""
        d = ai.defaults()
        if d["provider"] and not s.doc["ai"]["provider"]:
            s.doc["ai"].update({k: d[k] for k in ("provider", "base_url", "model")})
        s.fetched = not hosted()
    roll_plan(s.doc)


def commit() -> None:
    S.save(doc())
    ss().dirty = True


def remember() -> None:
    """Hosted only: fetch the kitchen this browser kept, then keep it up to date there. Nothing is written on the server."""
    s = ss()
    if not hosted():
        return
    with st.container(key="unseen"):
        st.markdown("<i class='unseen'></i>", unsafe_allow_html=True)
        if not s.fetched:
            kept = browser_memory(ask=True)
            if kept is not None:
                s.fetched = True
                if kept != "none" and not s.doc["shelf"]:
                    try:
                        s.doc = S.clean(json.loads(kept))
                    except ValueError:
                        pass
                    st.rerun()
        elif s.pop("forget", False):
            browser_memory(forget=True)
        else:
            empty_kitchen = doc() == S.blank()
            browser_memory(save=None if empty_kitchen else doc(), forget=empty_kitchen)


def roll_plan(d: dict) -> None:
    """A plan made two days ago starts today: drop the days that have passed."""
    p, now = d["plan"], today()
    if p["start"] and p["start"] != now.isoformat():
        gone = (now - date.fromisoformat(p["start"])).days
        p["fixed"] = {f"{int(k[0]) - gone}{k[1]}": v for k, v in p["fixed"].items() if int(k[0]) >= gone} if gone > 0 else {}
        p["done"] = []
        p["start"] = now.isoformat() if p["fixed"] else None


def cfg() -> dict:
    return {**doc()["ai"], "key": ss().get("ai_key", "")}


def helper_on() -> bool:
    c = cfg()
    if c["provider"] not in ai.providers() or not c["model"]:
        return False
    try:
        ai.address(c)
        return bool(ai.key_for(c) or not ai.providers()[c["provider"]][2] or c["provider"] == "omniroute")
    except ai.Unavailable:
        return False


# ------------------------------------------------------------------ plan
def current_plan() -> dict:
    """The tiffin for the current kitchen. Chosen dishes are remembered, so it only changes where it has to."""
    d, s = doc(), ss()
    p = d["plan"]
    sig = json.dumps([d["shelf"], d["rules"], p, [b["id"] for b in d["book"]], today().isoformat()], sort_keys=True)
    if s.get("plan_sig") != sig:
        made = E.plan(d["shelf"], rules(), today(), p["days"], tuple(p["meals"]), fixed=p["fixed"], ban=frozenset(p["ban"]), done=frozenset(p.get("done", [])),
                      book=book(), seed=p["seed"])
        fixed = {k: x["recipe"].id for k, x in made["slots"].items()}
        keep = {k: v for k, v in p["fixed"].items() if int(k[0]) >= p["days"] or k[1] not in p["meals"]}  # hidden days come back unchanged
        p["fixed"], p["start"] = {**keep, **fixed}, today().isoformat()
        s.plan = made
        s.plan_sig = json.dumps([d["shelf"], d["rules"], p, [b["id"] for b in d["book"]], today().isoformat()], sort_keys=True)
        commit()
    return s.plan


def best_now(meal: str | None = None) -> list[dict]:
    return E.ideas(doc()["shelf"], rules(), today(), meal, book())


def meal_now() -> str:
    from datetime import datetime
    h = datetime.now().hour
    return "D" if hosted() else "B" if h < 10 else "L" if h < 15 else "D"  # a server's clock says nothing about a visitor's kitchen


# ------------------------------------------------------------------ clicks
def act(a: str) -> None:
    """Every click in our own markup arrives here as 'verb:rest'. Unknown or stale ones are ignored."""
    verb, _, x = a.partition(":")
    s, d = ss(), doc()
    if verb == "go" and x in PAGES:
        s.page, s.dish, s.slot = x, None, None
    elif verb == "dish" and x in book():
        s.back, s.dish, s.slot = s.page, x, None
        s.pop("asked", None)
    elif verb == "slot" and x in s.get("plan", {}).get("slots", {}):
        s.back, s.dish, s.slot = "tiffin", s.plan["slots"][x]["recipe"].id, x
        s.pop("asked", None)
    elif verb == "close":
        s.dish = s.slot = None
    elif verb == "item" and x in d["shelf"]:
        s.dialog = ("item", x)
    elif verb == "spice" and x in C.ingredients():
        if x in d["shelf"]:
            del d["shelf"][x]
        else:
            d["shelf"][x] = {"g": 40.0, "by": None}
        commit()
    elif verb == "change" and x in s.get("plan", {}).get("slots", {}):
        p = d["plan"]
        p["ban"] = (p["ban"] + [p["fixed"].pop(x, "")])[-60:]
        p["seed"] += 1
        commit()
    elif verb == "fresh":
        p = d["plan"]
        p.update(fixed={}, ban=[], seed=p["seed"] + 1)
        commit()
    elif verb == "helper":
        s.dialog = ("helper", "")
    elif verb == "cooked":
        cooked()
    elif verb == "undo" and s.get("undo"):
        s.doc = json.loads(s.pop("undo"))
        s.doc["ai"] = d["ai"]  # keep the connection paired with its session-only key
        s.pop("exchange", None)
        s.pop("plan_sig", None)
        forget_widgets()
        s.toast = "Last change undone."
        commit()
    elif verb == "loosen":
        r = rules()
        d["rules"] = S.pack_rules({"Any cuisine": replace(r, cuisines=frozenset()), "Up to an hour": replace(r, max_minutes=60), "Some skill": replace(r, max_level=2),
                                   **{v[0]: replace(r, mode=k) for k, v in E.MODES.items()}}.get(x, r))
        forget_widgets()
        commit()


def forget_widgets() -> None:
    """House rules changed from outside their widgets: let the widgets pick up the new values."""
    for k in [k for k in ss() if str(k).startswith("rule_")]:
        del ss()[k]


def ask_box(week=False) -> None:
    s = ss()
    with st.container(key="askbox"):
        if not helper_on():
            stage("<h2>Ask Dabba</h2><p>Connect an AI helper and just say what is going on. It can update the shelf and house rules from one sentence, read a fridge photo or a receipt, "
                  "plan your week, rewrite a dish and answer questions while you cook. Everything else works without it.</p>", "ask_off")
            with st.container(horizontal=True, gap="small"):
                st.button("Connect a helper", type="primary", on_click=act, args=("helper:",))
                if s.get("undo"):
                    st.button("Undo last change", on_click=act, args=("undo:",))
            return
        stage(f"<h2>{'Plan it in your own words' if week else 'Ask Dabba'}</h2>", f"ask_head_{week}")
        hint = "Light lunches, fish on Friday, nothing Indian twice in a row." if week else "Four of us tonight, one has a nut allergy, 20 minutes, and the eggs are gone."
        with st.form(f"ask_form_{week}", clear_on_submit=True):
            question = st.text_area("What would you like?", placeholder=hint, max_chars=1500, height=80)
            with st.container(horizontal=True, gap="small"):
                go = st.form_submit_button("Plan meals" if week else "Ask", type="primary")
                for idea in ("Quick breakfasts and light lunches", "Use up what is going off first") if week else ("What should I cook tonight?", "Something easy, I am tired"):
                    if st.form_submit_button(idea):
                        question, go = idea, True
        last = s.get("exchange", {})
        if go and question.strip():
            with st.spinner("Reading that, then checking it against your kitchen"):
                try:
                    recipes = book()
                    raw = ai.talk(cfg(), doc(), today(), question, last.get("previous"), recipes, week=week)
                    new, done, refused, ideas = actions.apply(doc(), raw, today(), recipes)
                except (ai.Unavailable, ai.Unusable) as x:
                    st.error(str(x))
                    return
            reply = raw.get("reply") if isinstance(raw.get("reply"), str) else ""
            s.exchange = {"week": week, "previous": {"question": question, "reply": reply[:1500], "done": done, "refused": refused},
                          "ids": [x["recipe"].id for x in ideas]}
            if new != doc():
                s.undo, s.doc = json.dumps(doc()), new
                forget_widgets()
                commit()
            st.rerun()
        if last.get("week") == week:
            turn = last["previous"]
            chips = "".join(f"<span class='good'>{e(x.rstrip('.'))}</span>" for x in turn["done"])
            stage(f"<p class='said'><b>You:</b> {e(turn['question'])}</p>" + (f"<p class='said'>{e(turn['reply'].replace('*', ''))}</p>" if turn["reply"] else "")
                  + (f"<div class='chips'>{chips}</div>" if chips else "<p class='said'><b>Nothing in your kitchen was changed.</b></p>")
                  + "".join(f"<p class='said no'>{e(x)}</p>" for x in turn["refused"]), f"ask_answer_{week}")
            if last["ids"]:
                recipes = book()
                ideas = [d for i in last["ids"] if i in recipes and (d := E.resolve(recipes[i], doc()["shelf"], rules(), today()))]
                if ideas:
                    stage(parts.cards(ideas, doc()["shelf"]), "ask_ideas", act)
        if s.get("undo"):
            st.button("Undo last change", on_click=act, args=("undo:",))


def current_dish() -> dict | None:
    """The open dish, resolved: from the plan if it was opened there, otherwise against the shelf as it is now."""
    s = ss()
    if s.slot:
        return current_plan()["slots"].get(s.slot)
    r = book().get(s.dish)
    if not r:
        return None
    here = rules()
    d = E.resolve(r, doc()["shelf"], here, today())
    if d is None:  # opened from the cookbook: show it with shopping allowed
        d = E.resolve(r, doc()["shelf"], replace(here, mode="shop", cuisines=frozenset(), max_minutes=999, max_level=3), today())
    return d


def cooked() -> None:
    s, d = ss(), doc()
    x = current_dish()
    if not x:
        return
    s.undo = json.dumps(d)
    rescued = sum(x["uses"][i] for i in parts.saves(x, d["shelf"], 3))
    d["cooked"].append({"on": today().isoformat(), "name": x["recipe"].name, "rescued": round(rescued), "bought": len(x["buys"])})
    d["shelf"] = E.take(d["shelf"], x, today())
    p = d["plan"]
    for k, rid in list(p["fixed"].items()):
        if k == s.slot or (not s.slot and rid == x["recipe"].id and k[0] == "0"):
            del p["fixed"][k]
            if k[0] == "0":
                p["done"] = sorted({*p.get("done", []), k})
            break
    s.toast = f"Cooked. {round(rescued)} g of food saved from the bin." if rescued >= 20 else "Cooked. The shelf is up to date."
    s.dish = s.slot = None
    commit()


# ------------------------------------------------------------------ chrome
LOGO = ("<svg viewBox='0 0 34 44' aria-hidden='true'><path d='M9 12V8a8 6 0 0 1 16 0v4' fill='none' stroke='#3A0A2A' stroke-width='3.4'/>"
        "<rect x='2' y='11' width='30' height='10' rx='3' fill='#D92B1A'/><rect x='2' y='22' width='30' height='10' rx='3' fill='#FFB21A'/>"
        "<rect x='2' y='33' width='30' height='10' rx='3' fill='#006B47'/></svg>")


def masthead() -> None:
    page = ss().page
    nav = "".join(f"<button data-act='go:{k}' data-top{' aria-current=page' if k == page and not ss().dish else ''}>{v}</button>" for k, v in PAGES.items())
    on = helper_on()
    stage(f"<div class='mast'><button class='logo' data-act='go:kitchen' data-top aria-label='Dabba, home'>{LOGO}dabba</button><nav aria-label='Pages'>{nav}</nav>"
          f"<button class='helper{' on' if on else ''}' data-act='helper:'><i></i>{'AI helper on' if on else 'AI helper off'}</button></div>", "mast", act)


def house_rules(only: tuple[str, ...] = ("who", "tools", "time", "cuisine", "shop")) -> None:
    """The filters, each in its own popover whose button says what is set."""
    d = doc()
    r = d["rules"]

    def put(key, widget, conv=lambda v: v):
        def cb():
            r[key] = conv(ss()[widget])
            commit()
        return cb

    with st.container(horizontal=True, gap="small", key="rules"):
        if "who" in only:
            bits = [C.DIETS[r["diet"]][0]] if r["diet"] != "any" else []
            bits += ["no " + C.ALLERGENS[a].lower() for a in r["avoid"]]
            with st.popover(f"For {r['people']}: {parts.join(bits[:3]) + (' and more' if len(bits) > 3 else '') if bits else 'everyone eats everything'}"):
                st.number_input("People eating", 1, 12, r["people"], key="rule_people", on_change=put("people", "rule_people", int))
                st.pills("Allergies at the table", list(C.ALLERGENS), selection_mode="multi", default=r["avoid"], format_func=C.ALLERGENS.get, key="rule_avoid",
                         on_change=put("avoid", "rule_avoid", sorted))
                st.selectbox("Way of eating", list(C.DIETS), list(C.DIETS).index(r["diet"]), format_func=lambda k: C.DIETS[k][0], key="rule_diet", on_change=put("diet", "rule_diet"))
                st.multiselect("Never, just because", list(C.ingredients()), r["never"], format_func=lambda i: C.get(i).name, key="rule_never", placeholder="Foods nobody will eat",
                               on_change=put("never", "rule_never", sorted))
                st.slider("Calories per person, per day", 0, 3500, r["kcal"], 100, key="rule_kcal", format="%d kcal", help="0 cooks every recipe as written. Otherwise the tiffin adjusts portions.",
                          on_change=put("kcal", "rule_kcal", int))
        if "tools" in only:
            n = len(r["tools"])
            with st.popover("No cooking tools" if not n else parts.join([C.TOOLS[t] for t in C.TOOLS if t in r["tools"]]) if n <= 2 else f"{n} tools"):
                st.pills("What can you cook with?", list(C.TOOLS), selection_mode="multi", default=r["tools"], format_func=C.TOOLS.get, key="rule_tools", on_change=put("tools", "rule_tools", sorted))
                st.pills("Always in the cupboard", list(C.STAPLES), selection_mode="multi", default=r["staples"], format_func=lambda i: C.get(i).name.capitalize(), key="rule_staples",
                         on_change=put("staples", "rule_staples", sorted))
        if "time" in only:
            with st.popover(f"Up to {r['max_minutes']} min" + (", easy only" if r["max_level"] == 1 else "")):
                st.slider("Time, start to table", 5, 60, r["max_minutes"], 5, format="%d min", key="rule_max_minutes", on_change=put("max_minutes", "rule_max_minutes", int))
                st.segmented_control("Hardest dish I'd try", [1, 2], default=r["max_level"], format_func=C.LEVELS.get, key="rule_max_level", required=True,
                                     on_change=put("max_level", "rule_max_level", int))
        if "cuisine" in only:
            with st.popover(parts.join(r["cuisines"]) if 0 < len(r["cuisines"]) <= 2 else f"{len(r['cuisines'])} cuisines" if r["cuisines"] else "Any cuisine"):
                st.pills("Cuisines", list(C.cuisines()), selection_mode="multi", default=r["cuisines"], key="rule_cuisines", on_change=put("cuisines", "rule_cuisines", sorted))
        if "shop" in only:
            with st.popover(E.MODES[r["mode"]][0]):
                st.radio("Shopping", list(E.MODES), list(E.MODES).index(r["mode"]), key="rule_mode", format_func=lambda k: E.MODES[k][0],
                         captions=["Cook with what is here. Dishes may go without one small thing.", "Up to three missing things per dish.", "Any dish in the book."], on_change=put("mode", "rule_mode"))


def empty(meal: str | None = None) -> None:
    """Nothing fits: say why and offer the single change that helps most."""
    r = rules()
    opts = E.loosen(doc()["shelf"], r, today(), meal)
    btns = "".join(f"<button class='btn ghost small' data-act='loosen:{e(l)}'>{e(l)}: {n} more dish{'es' if n > 1 else ''}</button>" for l, n in opts[:3])
    say = "Nothing in the book fits all of that at once." if doc()["shelf"] else "Put a few foods on the shelf first, or switch to shopping."
    stage(f"<div class='note calm'><b>{say}</b> Allergies and diet always stay on.<div class='acts'>{btns}</div></div>", f"empty_{meal}", act)


# ------------------------------------------------------------------ dialogs
def dialogs() -> None:
    what = ss().pop("dialog", None)
    if what and what[0] == "item":
        item_dialog(what[1])
    elif what and what[0] == "helper":
        helper_dialog()
    if t := ss().pop("toast", None):
        st.toast(t)


@st.dialog("On the shelf")
def item_dialog(i: str) -> None:
    ing, entry = C.get(i), doc()["shelf"].get(i)
    if not entry:
        return
    left = E.days_left(entry, today())
    stage(f"<div style='display:flex;gap:1rem;align-items:center'><span style='width:110px;flex:none'>{parts.food(i)}</span><div><h2>{e(ing.name.capitalize())}</h2>"
          f"<p>{e(C.amount(i, entry['g']))}, {'best within ' + parts.when(left) if left is not None and left > 0 else parts.when(left)}</p></div></div>", "item_head")
    g = st.number_input("How much, in grams", 1, 50000, int(entry["g"]), step=50)
    by = st.date_input("Use by", date.fromisoformat(entry["by"]) if entry["by"] else None, format="DD/MM/YYYY", help="Leave empty if it keeps for months.")
    a, b = st.columns(2)
    if a.button("Save", type="primary", width="stretch"):
        doc()["shelf"][i] = {"g": float(g), "by": by.isoformat() if by else None}
        commit()
        st.rerun()
    if b.button("Take it off the shelf", width="stretch"):
        del doc()["shelf"][i]
        commit()
        st.rerun()


@st.dialog("AI helper")
def helper_dialog() -> None:
    st.write("Use a helper to read notes or photos, change a dish and plan your week in words. Dabba checks the food and the house rules. "
             "You can try a model here before choosing it.")
    book_, d = ai.providers(), doc()["ai"]
    names = ["", *book_]
    p = st.selectbox("Where the model runs", names, names.index(d["provider"]) if d["provider"] in names else 0, format_func=lambda k: book_[k][0] if k else "Off")
    if not p:
        ss().pop("probe_result", None)
        if d["provider"] and st.button("Switch it off", type="primary"):
            doc()["ai"], ss().ai_key = S.blank()["ai"], ""
            commit()
            st.rerun()
        return
    url = st.text_input("Address", d["base_url"] if d["provider"] == p and d["base_url"] else book_[p][1]) if p in ai.LOCAL else ""
    connection = {"provider": p, "base_url": url}
    try:
        address = ai.address(connection)
    except ai.Unavailable as x:
        ss().pop("probe_result", None)
        st.error(str(x))
        return
    same = p == d["provider"] and url == d["base_url"]
    saved = ss().ai_key if same else ""
    key = st.text_input("Your API key", type="password", key=f"helper_key_{p}_{address}",
                        placeholder="Using the current key" if saved or ai.key_for(connection) else "",
                        help="Kept for this visit only.") if book_[p][2] else ""
    key = key or saved
    try_cfg = {"provider": p, "base_url": url, "key": key, "model": ""}
    if st.button("Find models"):
        try:
            ss().found = ((p, url, key), ai.models(try_cfg))
        except ai.Unavailable as x:
            ss().found = None
            st.error(f"{x} " + ("Is Ollama running? Start it with: ollama serve" if p == "ollama" else "Check the address and key."))
    found = ss().get("found")
    options = list(found[1]) if found and found[0] == (p, url, key) else []
    if d["provider"] == p and d["model"] and d["model"] not in options:
        options.insert(0, d["model"])
    model = st.selectbox("Model", options, options.index(d["model"]) if d["model"] in options else 0 if options else None, accept_new_options=True, placeholder="Find models, or type a name")
    try_cfg["model"] = model
    signature = (p, url, key, model)
    if ss().get("probe_result", (None,))[0] != signature:
        ss().pop("probe_result", None)
    if hosted():
        st.caption("Your chosen provider receives the kitchen details, question or photo needed for each request. Nothing is saved on this server.")
    if st.button("Test this model", disabled=not model):
        with st.spinner("Trying a kitchen note and a picture. This can take up to 45 seconds"):
            ss().probe_result = (signature, ai.probe(try_cfg))
    result = ss().get("probe_result", (None, {}))[1]
    if result:
        {"good": st.success, "part": st.warning, "bad": st.error}[result["verdict"]]("  \n".join(result["lines"]))
    if st.button("Use this model", type="primary", disabled=not model):
        sees = d.get("sees") if same and key == saved and model == d["model"] else None
        doc()["ai"], ss().ai_key = {"provider": p, "base_url": url, "model": model, "sees": result.get("sees", sees)}, key
        commit()
        st.rerun()
