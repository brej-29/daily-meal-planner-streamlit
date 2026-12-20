"""Home: what is in the kitchen, and what it wants to become."""
from __future__ import annotations

import streamlit as st

from .. import ai
from .. import catalog as C
from .. import engine as E
from .. import pantry as P
from .. import store as S
from ..ui import parts
from ..ui.stage import e, stage
from . import common as X


def render() -> None:
    shelf = X.doc()["shelf"]
    if shelf:
        home(shelf)
    else:
        welcome()


def put_away(text: str) -> None:
    """Read the note with the helper if there is one, and with the rules either way."""
    found, unknown, note = {}, [], ""
    if X.helper_on():
        try:
            found, unknown = ai.read_shelf(X.cfg(), text, X.today())
            if not found:
                note = " The helper recognised no foods, so the built-in reader tried the note."
        except (ai.Unavailable, ai.Unusable) as x:
            note = f" The helper could not read it ({x}), so the built-in reader did."
    if not found:
        found, unknown = P.read(text, X.today())
    X.doc()["shelf"].update(found)
    X.commit()
    X.ss().toast = (f"{len(found)} thing{'s' if len(found) != 1 else ''} on the shelf." if found else "I did not recognise any food in that.") + \
        (f" Not in my larder: {parts.join(unknown[:4])}." if unknown else "") + note


def note_form(label: str, button: str, height: int = 130) -> None:
    with st.form("note", clear_on_submit=True):
        text = st.text_area(label, height=height, placeholder="half a cabbage, 3 eggs, spinach that's going off, a tin of chickpeas…", max_chars=1500, key="note_text")
        with st.container(horizontal=True, gap="small"):
            go = st.form_submit_button(button, type="primary")
            demo = st.form_submit_button("Use an example kitchen") if not X.doc()["shelf"] else False
    if demo:
        found, _ = P.read(X.EXAMPLE, X.today())
        X.doc()["shelf"] = found
        X.commit()
        st.rerun()
    if go and text.strip():
        with st.spinner("Putting things away"):
            put_away(text)
        st.rerun()
    if X.helper_on():
        photo_form()


def photo_form() -> None:
    if X.cfg().get("sees") is False:
        st.caption("This model could not read the test picture. Add food with a note instead.")
        return
    photo = st.file_uploader("Photo of a fridge, cupboard or receipt", type=["jpg", "jpeg", "png", "webp"])
    s = X.ss()
    if not photo or s.get("photo_id") != photo.file_id:
        s.pop("photo_food", None)
    if not photo:
        return
    if st.button("Read this photo"):
        try:
            with st.spinner("Reading the photo"):
                found, _ = ai.read_shelf(X.cfg(), "", X.today(), photo=photo.getvalue())
            s.photo_id, s.photo_food = photo.file_id, found
        except (ai.Unavailable, ai.Unusable) as x:
            s.pop("photo_food", None)
            st.error(str(x))
    if "photo_food" in s:
        if not s.photo_food:
            st.caption("No foods recognised. Try a closer photo or a note.")
            return
        st.caption("Untick anything that should stay off the shelf.")
        picked = {i: v for i, v in s.photo_food.items() if st.checkbox(f"{C.get(i).name}, {C.amount(i, v['g'])}",
                  value=True, key=f"seen_{photo.file_id}_{i}")}
        if st.button("Put selected food on the shelf", disabled=not picked):
            X.doc()["shelf"].update(picked)
            s.pop("photo_food")
            X.commit()
            st.rerun()


def welcome() -> None:
    a, b = st.columns([1.08, 1], gap="large")
    with a:
        stage("<h1>What is in the kitchen?</h1><p class='lead'>Type it the way you would tell a friend. Dabba finds dinner in it, starting with whatever is about to turn.</p>", "hello")
        note_form("What you have, in your own words", "Put it on the shelf")
        X.house_rules(("who", "tools"))
    with b:
        stage(f"<div class='feature drop'>{parts.plate(C.recipes()['shakshuka'])}</div>", "welcome_plate")
    X.ask_box()
    stage("<div class='facts'><div><b>60%</b><span>of the food thrown away in the world is thrown away at home (UNEP, 2024)</span></div>"
          f"<div><b>{len(C.recipes())}</b><span>dishes, each with swaps worked out for {len(C.ALLERGENS)} allergens</span></div>"
          "<div><b>0</b><span>accounts, trackers or keys needed. It runs without the internet</span></div></div>", "facts")


def many(i: str) -> bool:
    name = C.get(i).name
    return name.endswith("s") and not name.endswith("ss")


def headline(due: list[tuple[int, str]]) -> str:
    if not due:
        return "Nothing is in a hurry."
    n, i = due[0]
    name, verb = C.get(i).name, "are" if many(i) else "is"
    return f"The {name} {verb} on {'their' if verb == 'are' else 'its'} last day." if n <= 1 else f"Use the {name} within {n} days."


def home(shelf: dict) -> None:
    on = X.today()
    due = sorted((n, i) for i, x in shelf.items() if (n := E.days_left(x, on)) is not None and 0 <= n <= 4)
    meal = X.ss().get("meal") or X.meal_now()
    top = X.best_now(meal)
    urgent = next((i for n, i in due if any(i in d["uses"] for d in top)), None)  # the headline and the plate tell one story
    if urgent:
        due.sort(key=lambda t: (t[1] != urgent, t))
        top = [d for d in top if urgent in d["uses"]]
    a, b = st.columns([1.02, 1], gap="large")
    with a:
        others = [i for _, i in due[1:4]]
        lead = f"The {e(parts.join([C.get(i).name for i in others]))} {'come' if len(others) > 1 or many(others[0]) else 'comes'} next." if others else "Cook whatever you feel like."
        stage(f"<h1>{e(headline(due))}</h1><p class='lead'>{lead}</p><div class='acts'>"
              + (f"<button class='btn red' data-act='dish:{e(top[0]['recipe'].id)}' data-top>Cook this now</button>" if top else "")
              + "<button class='btn ghost' data-act='go:tiffin' data-top>Pack a tiffin for the week</button></div>", "hero", X.act)
    with b:
        if top:
            d = top[0]
            stage(f"<div class='feature'><button data-act='dish:{e(d['recipe'].id)}' data-top class='drop' aria-label='Open {e(d['recipe'].name)}'>{parts.plate(d['recipe'], d)}</button>"
                  f"<div class='label'><b>{e(d['recipe'].name)}</b><span>{parts.reason(d, shelf)}</span></div></div>", "hero_plate", X.act)

    X.ask_box()
    shelf_row(shelf, on)
    with st.expander("Add food to the shelf", expanded=len(shelf) < 4):
        note_form("What else is there?", "Put it on the shelf", 90)
    spice_tin(shelf)
    menu(meal)


def shelf_row(shelf: dict, on) -> None:
    def order(i):
        n = E.days_left(shelf[i], on)
        return (n if n is not None else 999, C.get(i).name)

    jars = []
    for i in sorted((i for i in shelf if C.get(i).aisle != "spices"), key=order):
        n = E.days_left(shelf[i], on)
        cls = "gone" if n is not None and n < 0 else "now" if n is not None and n <= 1 else "soon" if n is not None and n <= 4 else ""
        tag = f"<span class='due {cls}'>{parts.when(n)}</span>" if n is not None else ""
        jars.append(f"<button class='jar' data-act='item:{i}' title='Change or remove'>{parts.food(i)}<b>{e(C.get(i).name)}</b><small>{e(C.amount(i, shelf[i]['g']))}</small>{tag}</button>")
    stage(f"<h2>On the shelf</h2><div class='shelf'>{''.join(jars)}</div><div class='shelfline'></div>", "shelf", X.act)


def spice_tin(shelf: dict) -> None:
    """The round spice tin every Indian kitchen has: seven bowls, tap to fill."""
    import math
    cells = []
    for n, i in enumerate(C.SPICE_BOX):
        a = (n - 1) * math.tau / 6 - math.pi / 2
        x, y = (50, 50) if n == 0 else (50 + 31.5 * math.cos(a), 50 + 31.5 * math.sin(a))
        ing = C.get(i)
        cells.append(f"<button style='left:{x:.1f}%;top:{y:.1f}%;--c:{ing.colour}' data-act='spice:{i}' aria-pressed='{str(i in shelf).lower()}' aria-label='{e(ing.name)}' title='{e(ing.name)}'></button>")
    rest = [i for i in C.ingredients() if C.get(i).aisle == "spices"]
    names = "".join(f"<button data-act='spice:{i}' aria-pressed='{str(i in shelf).lower()}'>{e(C.get(i).name)}</button>" for i in rest)
    stage(f"<div class='spices'><div class='masala'>{''.join(cells)}</div><div><h2>Your spice tin</h2><p>Tap what you own. Most dishes want one or two of these.</p>"
          f"<div class='spicelist'>{names}</div></div></div>", "spices", X.act)


def menu(meal: str) -> None:
    stage("<h2 style='margin-top:2.2rem'>What shall we make?</h2>", "menu_head")
    with st.container(horizontal=True, gap="medium", vertical_alignment="bottom", key="wishbar"):
        wish = st.text_input("What do you feel like?", placeholder="something quick and spicy, no dairy…", key="wish", max_chars=200)
        st.segmented_control("Meal", list(C.MEALS), default=meal, format_func=C.MEALS.get, key="meal", required=True)
    X.house_rules()
    r, want = X.rules(), None
    if wish.strip():
        r, want = P.crave(wish, r)
        meal = want["meal"] or meal
        if want["said"]:
            stage(f"<div class='chips' style='margin:0'>{''.join(f'<span class=good>{e(s)}</span>' for s in want['said'])}</div>", "said")
    found = E.ideas(X.doc()["shelf"], r, X.today(), meal, X.book())
    if want and (want["want"] or want["base"]):
        def fit(d):
            ids = {l["id"] for l in d["lines"] if l["state"] != "skip"}
            hot = {"green_chilli", "chilli_flakes"}
            return len((want["want"] - hot) & ids) + bool(want["want"] & hot & ids) + (d["recipe"].base == want["base"] or bool(want["base"] and want["base"] in d["recipe"].name.lower()))
        hits = [d for d in found if fit(d)]
        found = sorted(hits, key=lambda d: (-fit(d), -E.score(d))) or found
        if not hits:
            st.caption("Nothing matches that wish exactly, so here is the closest the shelf can do.")
    if X.helper_on():
        with st.container(horizontal=True, gap="small", vertical_alignment="center"):
            if st.button("Invent something new from my shelf", type="primary", key="invent"):
                invent(r, wish, meal)
            st.caption(f"Written by {X.cfg()['model']}, checked by Dabba.")
    if not found:
        X.empty(meal)
        return
    n = X.ss().get("menu_n", 8)
    stage(parts.cards(found[:n], X.doc()["shelf"]), "menu", X.act)
    if len(found) > n and st.button(f"Show more ({len(found) - n} left)", key="more"):
        X.ss().menu_n = n + 8
        st.rerun()


def invent(r: E.Rules, wish: str, meal: str) -> None:
    with st.spinner("Writing a recipe, then checking it"):
        try:
            made, info = ai.invent(X.cfg(), X.doc()["shelf"], r, X.today(), wish, meal)
        except ai.Unavailable as x:
            st.error(f"{x} The cookbook below still works.")
            return
        except ai.Unusable as x:
            st.warning(f"Two ideas came back and neither passed the checks: {x} The cookbook below still works.")
            return
    d = X.doc()
    d["book"] = [b for b in d["book"] if b["id"] != made.id][-39:] + [S.to_json(made)]
    X.ss().setdefault("claims", {})[made.id] = info
    X.ss().update(dish=made.id, slot=None, back="kitchen")
    X.commit()
    st.rerun()
