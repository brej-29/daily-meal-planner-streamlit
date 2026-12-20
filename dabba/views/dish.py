"""One dish, up close: what goes in, what was swapped and why, and how to cook it."""
from __future__ import annotations

from dataclasses import replace

import streamlit as st

from .. import ai
from .. import catalog as C
from .. import engine as E
from .. import store as S
from ..ui import parts
from ..ui.stage import e, stage
from . import common as X


def line(l: dict) -> str:
    i, was = C.get(l["id"]), C.get(l["was"])
    if l["state"] == "skip":
        return f"<li class='skip'>{parts.food(l['id'])}<div><b>{e(i.name)}</b><small>Left out: {e(l['why'])}.</small></div><span class='amt'></span></li>"
    tag = "<span class='tagbuy'>buy</span>" if l["state"] == "buy" else ""
    note = ""
    if l["id"] != l["was"]:
        tag = "<span class='tagswap'>swap</span>" + tag
        note = f"<small>Instead of {e(was.name)}: {e(l['why'])}.</small>"
    return f"<li>{parts.food(l['id'])}<div><b>{e(i.name)}</b>{tag}{note}</div><span class='amt'>{e(C.amount(l['id'], l['g']))}</span></li>"


def render() -> None:
    s, shelf, rules = X.ss(), X.doc()["shelf"], X.rules()
    r = X.book().get(s.dish)
    d = X.current_dish() if r else None
    back = {"kitchen": "the kitchen", "tiffin": "the tiffin", "cookbook": "the cookbook"}.get(s.get("back"), "the kitchen")
    top = f"<button class='btn ghost small' data-act='close:' data-top style='margin-bottom:1.2rem!important'>Back to {back}</button>"
    if not r or not d:
        why = E.blockers(r, rules) if r else ["it is no longer in the book"]
        stage(f"{top}<h1>{e(r.name) if r else 'Gone'}</h1><p class='lead'>Not for this table: {e(parts.join(why) or 'it does not fit your house rules')}.</p>", "dish_no", X.act)
        return
    bad = E.unsafe(d["lines"], rules)  # second look, independent of how the dish was put together
    if bad:
        stage(f"{top}<div class='note'><b>Stopped.</b> This dish does not match your house rules: {e('; '.join(bad))}</div>", "dish_stop", X.act)
        return

    if s.get("variation", (None,))[0] == r.id and st.button("Back to the original dish"):
        _, s.dish, s.slot = s.pop("variation")
        st.rerun()
    allergens = sorted({C.ALLERGENS[a] for l in d["lines"] if l["state"] != "skip" for a in C.get(l["id"]).allergens})
    chips = [f"<span>{r.total} min" + (f", {r.hands_on} of them busy" if r.hands_on < r.total else "") + "</span>", f"<span>{e(r.cuisine)}</span>", f"<span>{C.LEVELS[r.level]}</span>",
             f"<span>{e(parts.join([C.TOOLS[t] for t in C.TOOLS if t in d['tools']])) or 'No tools'}</span>"]
    if rules.avoid:
        chips.append(f"<span class='good'>No {e(parts.join([C.ALLERGENS[a].lower() for a in sorted(rules.avoid)]))}</span>")
    notes = "".join(f"<li>{e(c)}</li>" for c in parts.cautions(d))
    label = parts.label_check(d, rules)
    claims = s.get("claims", {}).get(r.id)
    invented = ""
    if r.by_ai:
        bits = [e(claims["why"])] if claims and claims["why"] else []
        if claims and claims["claimed_kcal"]:
            bits.append(f"The model said {claims['claimed_kcal']:.0f} kcal per person. Worked out from USDA data it is {d['kcal']:.0f}.")
        if claims and claims["fixed"]:
            bits.append("Amounts corrected: " + e("; ".join(claims["fixed"])) + ".")
        invented = f"<div class='note' style='margin-top:1.2rem'><b>Invented for your shelf.</b> {' '.join(bits)} Nobody has cooked this one before, so taste as you go.</div>"
    if r.id.startswith("mix."):
        invented = "<div class='note calm' style='margin-top:1.2rem'><b>Improvised from your shelf.</b> Not from the book: this is a cook's formula filled with what you have. Taste as you go.</div>"
    steps = "".join(f"<li><div>{parts.step_html(t, d, n)}</div></li>" for n, t in enumerate(d["steps"]))
    facts = "".join(f"<div><b>{v}</b><span>{k}</span></div>" for k, v in (
        ("kcal each", f"{d['kcal']:.0f}"), ("protein", f"{d['protein']:.0f} g"), ("fibre", f"{d['fibre']:.0f} g")))
    lines = sorted(d["lines"], key=lambda l: {"buy": 0, "home": 1, "skip": 2}[l["state"]])
    stage(
        f"{top}<div class='dish'><div class='big drop'>{parts.plate(r, d)}</div><div><h1>{e(r.name)}</h1><div class='chips'>{''.join(chips)}</div>{invented}"
        f"<div class='facts'>{facts}</div><h3 style='margin-top:1.4rem;font-size:1.5rem'>For {d['people']}{'' if abs(d['scale'] - 1) < .04 else ', portions fitted to your day'}</h3>"
        f"<ul class='ing' style='margin-top:.4rem'>{''.join(line(l) for l in lines)}</ul>"
        f"<ol class='steps'>{steps}</ol>"
        + (f"<div class='note calm'><b>Cook it safely</b><ul style='margin:.3rem 0 0;padding-left:1.2rem'>{notes}</ul></div>" if notes else "")
        + f"<p style='margin-top:1.1rem'><b>Contains:</b> {e(parts.join(allergens)) if allergens else 'none of the 14 allergens tracked here'}. {e(label)}</p>"
        f"<div class='acts'><button class='btn red' data-act='cooked:' data-top>I cooked this</button></div></div></div>", "dish", X.act)

    if X.helper_on():
        _, right = st.columns([1, 1.02], gap="large")
        with right:
            change(d, rules)
            q = st.text_input("Stuck? Ask about this dish", placeholder="Can I use the oven instead?", max_chars=300, key=f"ask_{r.id}")
            if q and s.get("asked", (None, None, None))[:2] != (r.id, q):
                try:
                    s.asked = (r.id, q, st.write_stream(ai.answer(X.cfg(), d, rules, q)))
                except ai.Unavailable as x:
                    st.error(str(x))
            elif q:
                st.write(s.asked[2])
            if q:
                st.caption("The helper can be wrong. Allergy checks cover the recipe above, not this answer.")


def change(d, rules):
    r, s = d["recipe"], X.ss()
    with st.expander("Change this dish"):
        wish = st.text_input("What would you change?", max_chars=300, key=f"change_{r.id}")
        go = st.button("Make this change", disabled=not wish.strip())
        with st.container(horizontal=True, gap="small"):
            for idea in ("Spicier", "Milder for kids", "More protein", "Quicker"):
                if st.button(idea):
                    wish, go = idea, True
        if go:
            meal = s.slot[1] if s.slot else r.meals[0]
            try:
                with st.spinner("Changing the recipe and checking it"):
                    made, info = ai.invent(X.cfg(), X.doc()["shelf"], rules, X.today(), wish, meal, original=d)
            except (ai.Unusable, ai.Unavailable) as x:
                st.error(str(x))
                return
            if made.name == r.name:
                made = replace(made, name=f"{made.name}, {ai._tidy(wish, 30).lower()}")
            own = X.doc()["book"]
            used = {b["id"] for b in own}
            if made.id in used:
                suffix = next(n for n in range(2, len(used) + 3) if f"{made.id}_{n}" not in used)
                made = replace(made, id=f"{made.id}_{suffix}")
            if len(own) >= 40:
                own.pop(next(n for n, b in enumerate(own) if b["id"] != r.id))
            own.append(S.to_json(made))
            s.setdefault("claims", {})[made.id] = info
            s.variation, s.dish, s.slot = (made.id, r.id, s.slot), made.id, None
            X.commit()
            st.rerun()
