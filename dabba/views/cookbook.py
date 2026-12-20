"""Every dish, sorted by how far it is from being on the table."""
from __future__ import annotations

from dataclasses import replace

import streamlit as st

from .. import catalog as C
from .. import engine as E
from .. import store as S
from ..ui import parts
from ..ui.stage import e, stage
from . import common as X


def render() -> None:
    shelf, rules = X.doc()["shelf"], replace(X.rules(), mode="few")
    everything = S.book(X.doc())
    dishes = E.ideas(shelf, rules, X.today(), book=everything, max_buys=99)
    stage(f"<h1>{len(dishes)} dishes you can eat.</h1><p class='lead'>Out of {len(everything)}. The rest do not fit the people or the kitchen.</p>", "book_head")
    with st.container(horizontal=True, gap="medium", vertical_alignment="bottom"):
        q = st.text_input("Find a dish or an ingredient", placeholder="aubergine, soup, dal…", key="book_q", max_chars=60).strip().lower()
        meal = st.pills("Meal", list(C.MEALS), format_func=C.MEALS.get, key="book_meal")
    X.house_rules(("who", "tools", "time", "cuisine"))

    def match(r: C.Recipe, ids) -> bool:
        return (not meal or meal in r.meals) and (not q or q in r.name.lower() or q in r.cuisine.lower() or q == r.base or any(q in C.get(i).name for i in ids))

    shown = [d for d in dishes if match(d["recipe"], [l["id"] for l in d["lines"] if l["state"] != "skip"])]
    groups = (("On the table tonight", [d for d in shown if not d["buys"]]), ("One to three things short", [d for d in shown if 1 <= len(d["buys"]) <= 3]),
              ("Worth a shopping trip", [d for d in shown if len(d["buys"]) > 3]))
    for n, (title, found) in enumerate(groups):
        if not found:
            continue
        full = X.ss().get(f"open_{n}") or bool(q)
        stage(f"<h2 style='margin-top:1.8rem'>{title} <span style='color:var(--ink)'>{len(found)}</span></h2>{parts.cards(found if full else found[:8], shelf)}", f"book_{n}", X.act)
        if not full and len(found) > 8 and st.button(f"Show all {len(found)}", key=f"all_{n}"):
            X.ss()[f"open_{n}"] = True
            st.rerun()
    if not shown:
        stage("<div class='note calm'><b>No dish matches that.</b> Try a single ingredient, or clear the search.</div>", "book_none")
    fine = {d["recipe"].id for d in dishes}
    out = [r for r in everything.values() if r.id not in fine and match(r, [l.id for l in r.lines])]
    if out:
        with st.expander(f"{len(out)} dishes left out, and why"):
            rows = "".join(f"<tr><td><b>{e(r.name)}</b></td><td>{e(parts.join(E.blockers(r, rules)) or 'does not fit')}</td></tr>" for r in out)
            stage(f"<div class='scroll'><table><tr><th>Dish</th><th>Why not</th></tr>{rows}</table></div>", "book_out")
