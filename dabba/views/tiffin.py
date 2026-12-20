"""The plan: one tiffin per day, one tin per meal, and the shortest shopping list that fills them."""
from __future__ import annotations

from datetime import timedelta

import streamlit as st

from .. import catalog as C
from .. import engine as E
from .. import pantry as P
from ..ui import parts
from ..ui.stage import e, stage
from . import common as X

SWAP = "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'><path d='M4 9a8 8 0 0 1 14-3l2 2M20 3v5h-5M20 15a8 8 0 0 1-14 3l-2-2M4 21v-5h5'/></svg>"


def tin(key: str, d: dict | None, shelf: dict, done: bool) -> str:
    meal = C.MEALS[key[1]]
    if done:
        return f"<div class='tin empty'><div class='open'>{meal} is eaten</div></div>"
    if not d:
        return f"<div class='tin empty'><div class='open'>Nothing fits for {meal.lower()}. Try adding food or allowing some shopping.</div></div>"
    r = d["recipe"]
    uses = parts.saves(d, shelf, 3)
    line = f"uses the {C.get(uses[0]).name}" if uses else f"buy {len(d['buys'])}" if d["buys"] else "all at home"
    return (f"<div class='tin' style='{parts.skin(r)}'><button class='open' data-act='slot:{key}' data-top aria-label='{meal}: {e(r.name)}'>{parts.plate(r, d, 'tin')}</button>"
            f"<div class='cap'><b>{e(r.name)}</b><span>{meal}, {r.total} min, {e(line)}</span></div>"
            f"<button class='chg' data-act='change:{key}' title='Something else' aria-label='Something else for {meal.lower()}'>{SWAP}</button></div>")


def render() -> None:
    d, shelf = X.doc(), X.doc()["shelf"]
    p = d["plan"]

    def put(key, widget):
        def cb():
            v = X.ss()[widget]
            p[key] = [m for m in C.MEALS if m in v] or p[key] if key == "meals" else v
            X.commit()
        return cb

    plan = X.current_plan()
    slots = plan["slots"]
    bought, risk = len(plan["shopping"]), plan["at_risk"]
    perish = {i for i in risk if i not in plan["spoils"]}
    title = "Pack the tiffin." if not slots else f"{len(slots)} meals, {bought} thing{'s' if bought != 1 else ''} to buy." if bought else f"{len(slots)} meals, nothing to buy."
    stage(f"<h1>{title}</h1>", "tiffin_head")
    if X.helper_on():
        X.ask_box(week=True)
    with st.container(horizontal=True, gap="medium", vertical_alignment="bottom"):
        st.segmented_control("Days", list(range(1, 8)), default=p["days"], key="plan_days", required=True, on_change=put("days", "plan_days"))
        st.pills("Meals", list(C.MEALS), selection_mode="multi", default=p["meals"], format_func=C.MEALS.get, key="plan_meals", on_change=put("meals", "plan_meals"))
    X.house_rules()

    cols = []
    for n in range(p["days"]):
        on = X.today() + timedelta(days=n)
        day = [slots[k] for m in p["meals"] if (k := f"{n}{m}") in slots]
        name = "Today" if n == 0 else "Tomorrow" if n == 1 else on.strftime("%A")
        tins = "".join(tin(f"{n}{m}", slots.get(f"{n}{m}"), shelf, f"{n}{m}" in p.get("done", [])) for m in p["meals"])
        cols.append(f"<section class='tiffin'><div class='day'>{name}</div><div class='sum'>{sum(x['kcal'] for x in day):.0f} kcal, {sum(x['protein'] for x in day):.0f} g protein each</div>"
                    f"<div class='handle'></div><div class='stack'>{tins}</div></section>")
    stage(f"<div class='rack'>{''.join(cols)}</div><div class='acts' style='margin-top:0'><button class='btn ghost small' data-act='fresh:'>Start again with different dishes</button></div>", "rack", X.act)

    a, b = st.columns([1.35, 1], gap="large")
    with a:
        shopping(plan)
    with b:
        facts = f"<div><b>{plan['rescued']:.0f} g</b><span>cooked within three days of its date</span></div>"
        if risk:
            facts += f"<div><b>{len(perish)} of {len(risk)}</b><span>foods that would run out of time get used up</span></div>"
        left = [f"{C.get(i).name} ({C.amount(i, g)})" for i, g in sorted(plan["spoils"].items(), key=lambda t: -t[1]) if g >= 20]
        stage(f"<h2>What it saves</h2><div class='facts'>{facts}</div>"
              + (f"<div class='note'><b>Still at risk:</b> {e(parts.join(left[:6]))}. Freeze it, or eat it as a snack.</div>" if left else "<div class='note calm'><b>Nothing left to spoil</b> by the end of this plan.</div>"), "saves")


def shopping(plan: dict) -> None:
    need = plan["shopping"]
    if not need:
        stage("<h2>Shopping list</h2><p style='margin-top:.7rem'>Empty. Everything is already in the kitchen.</p>", "shop")
        return
    body, plain = "", []
    for aisle, label in C.AISLES.items():
        items = [(i, g) for i, g in need.items() if C.get(i).aisle == aisle]
        if items:
            body += f"<h3>{label}</h3><ul>" + "".join(f"<li>{e(C.get(i).name)}<span>{e(C.amount(i, g))}</span></li>" for i, g in items) + "</ul>"
            plain += [label.upper(), *(f"  [ ] {C.get(i).name}, {C.amount(i, g)}" for i, g in items), ""]
    stage(f"<h2 style='margin-bottom:1rem'>Shopping list</h2><div class='list{' cols' if len(need) > 7 else ''}'>{body}</div>", "shop")
    st.download_button("Save the list as text", "\n".join(plain), "dabba-shopping.txt", "text/plain")
    if st.button("I bought all of this", key="bought"):
        shelf = X.doc()["shelf"]
        for i, g in need.items():
            old = shelf.get(i, {"g": 0, "by": None})
            shelf[i] = {"g": old["g"] + g, "by": old["by"] or P.shelf_life(i, X.today())}
        X.commit()
        X.ss().toast = "On the shelf."
        st.rerun()
