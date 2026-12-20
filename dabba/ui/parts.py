"""Turn dishes and foods into markup. Pure functions, no Streamlit."""
from __future__ import annotations

import re
from datetime import date

from .. import catalog as C
from .. import engine as E
from .stage import e
from .theme import CUISINE_GROUND, GROUNDS

RIMS = {"haldi": "#1C3FAA", "leaf": "#FFB21A", "blue": "#FFB21A", "chilli": "#1C3FAA", "sky": "#D92B1A", "plum": "#FFB21A", "rice": "#006B47"}


SHAPED = {"bread": "toast", "gf_bread": "toast", "flatbread": "flatbread", "chapati": "flatbread", "tortilla": "flatbread", "corn_tortilla": "flatbread"}


def ground(r: C.Recipe) -> str:
    return CUISINE_GROUND.get(r.cuisine, "rice")


def skin(r: C.Recipe) -> str:
    g, t = GROUNDS[ground(r)]
    return f"--g:{g};--t:{t}"


def plate(r: C.Recipe, d: dict | None = None, vessel: str | None = None) -> str:
    """Canvas for a dish. With ``d`` it shows what is really going in: swaps look different, skipped things are absent."""
    real = {l["was"]: l for l in d["lines"]} if d else {}
    bits = []
    for i in r.shown:
        l = real.get(i)
        if l and l["state"] == "skip":
            continue
        ing = C.get(l["id"] if l else i)
        if ing.glyph != "none":
            bits.append(f"{ing.glyph}:{ing.colour}")
    spec = "|".join((vessel or r.vessel, r.base, r.colour, ",".join(bits), r.id, RIMS[ground(r)]))
    return f"<canvas data-plate='{e(spec)}' role='img' aria-label='{e(r.name)}'></canvas>"


def food(i: str) -> str:
    """Small picture of one ingredient: loose pieces, or a tin of it when it has no shape of its own."""
    ing = C.get(i)
    if i in SHAPED:
        spec = f"heap|{SHAPED[i]}|{ing.colour}||{i}|"
    elif ing.glyph in ("none", "swirl", "drizzle", "dollop"):
        wet = ing.aisle in ("basics", "dairy") or i in ("tahini", "peanut_butter", "coconut_milk", "canned_tomato", "tomato_paste")
        spec = f"tin|{'soup' if wet else 'grain'}|{ing.colour}||{i}|"
    else:
        spec = f"heap|scatter|{ing.colour}|{ing.glyph}:{ing.colour}|{i}|"
    return f"<canvas data-plate='{e(spec)}' aria-hidden='true'></canvas>"


def when(days: int | None) -> str:
    if days is None:
        return "keeps"
    return "past its date" if days < 0 else "today" if days == 0 else "1 day" if days == 1 else f"{days} days"


def join(words: list[str]) -> str:
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1] if words else ""


def saves(d: dict, shelf: dict, horizon: int = 4) -> list[str]:
    """Names of foods in this dish that are close to their date, most urgent first."""
    on = date.fromisoformat(d["on"])
    due = [(E.days_left(shelf[i], on), i) for i in d["uses"] if i in shelf and E.days_left(shelf[i], on) is not None]
    return [i for n, i in sorted(due) if 0 <= n <= horizon]


def reason(d: dict, shelf: dict) -> str:
    """The one line under a dish: what it rescues, then what is missing."""
    out = []
    if s := saves(d, shelf):
        out.append(f"Uses up the <b>{e(join([C.get(i).name for i in s[:2]]))}</b>.")
    if d["buys"]:
        names = [C.get(i).name for i in d["buys"]]
        out.append(f"Buy {e(join(names))}." if len(names) <= 3 else f"Buy {len(names)} things.")
    elif not s:
        out.append("You have everything.")
    gaps = [C.get(l["was"]).name for l in d["lines"] if l["state"] == "skip" and not next(x for x in d["recipe"].lines if x.id == l["was"]).optional]
    if gaps:
        out.append(f"Made without {e(join(gaps[:2]))}.")
    return " ".join(out)


def card(d: dict, shelf: dict) -> str:
    r = d["recipe"]
    return (f"<button class='card' style='{skin(r)}' data-act='dish:{e(r.id)}' data-top><span class='art'>{plate(r, d)}</span>"
            f"<span class='nm'>{e(r.name)}</span><span class='meta'>{r.total} min · {e(r.cuisine)} · {C.LEVELS[r.level].lower()}</span>"
            f"<span class='use'>{reason(d, shelf)}</span></button>")


def cards(dishes: list[dict], shelf: dict) -> str:
    return f"<div class='cards'>{''.join(card(d, shelf) for d in dishes)}</div>"


def step_html(text: str, d: dict, n: int) -> str:
    """A step with the real ingredient names, crossed-out leftovers of anything skipped, and tappable timers."""
    real = {l["was"]: l for l in d["lines"]}

    def name(m):
        l = real.get(m[1])
        if l is None:
            return e(C.get(m[1]).name)
        return f"<s title='left out'>{e(C.get(l['was']).name)}</s>" if l["state"] == "skip" else f"<b>{e(C.get(l['id']).name)}</b>"

    def clock(m):
        label = f"{m[1]} min{m[2]}"
        return f"<button class='tm' data-clock='{e(d['recipe'].id)}-{n}-{m.start()}' data-s='{int(m[1]) * 60}' data-label='{label}' title='Start a timer'>{label}</button>"

    return re.sub(r"\((\d{1,3}) min([^)&<]{0,24})\)", clock, re.sub(r"\{(\w+)\}", name, e(text)))


def cautions(d: dict) -> list[str]:
    """Food-safety notes worked out from what is in the pan. Temperatures follow USDA and UK FSA consumer advice."""
    ids = {l["id"] for l in d["lines"] if l["state"] != "skip"}
    kinds = set().union(*(C.get(i).kinds for i in ids))
    out = []
    if "chicken" in kinds:
        out.append("Poultry is done at 74 °C in the thickest part, with no pink and clear juices.")
    if ids & {"beef_mince", "lamb_mince", "pork_mince", "pork_loin", "bacon"}:
        out.append("Cook mince and pork until no pink is left, 71 °C for mince.")
    if kinds & {"fish", "shellfish"} and ids & {"white_fish", "salmon", "prawns"}:
        out.append("Fish should flake and be opaque. Prawns turn fully pink.")
    if "cooked_rice" in ids:
        out.append("Leftover rice: only if it was chilled within an hour and is under a day old. Heat it once, until steaming.")
    if "kidney_beans" in ids:
        out.append("Use tinned kidney beans. Dried ones must be boiled hard for 10 minutes first.")
    return out


def label_check(d: dict, rules: E.Rules) -> str:
    """Bought sauces, stock and bread vary by brand, so say which labels to read."""
    if not rules.avoid:
        return ""
    packed = [C.get(l["id"]).name for l in d["lines"] if l["state"] != "skip" and C.get(l["id"]).aisle in ("basics", "bakery", "tins", "spices") and l["id"] not in C.STAPLES
              and l["id"] not in ("olive_oil", "honey", "coconut_oil")]
    return f"Recipes differ between brands. Read the label on: {join(packed[:6])}." if packed else ""
