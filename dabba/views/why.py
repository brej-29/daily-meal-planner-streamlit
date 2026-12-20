"""The case for Dabba: the problem, what the evidence says, what was measured here, and where it falls short."""
from __future__ import annotations

import json
from functools import lru_cache

from .. import catalog as C
from ..ui.stage import e, stage
from . import common as X

UNEP = "https://www.unep.org/resources/publication/food-waste-index-report-2024"
WRAP = "https://www.wrap.ngo/resources/report/household-food-and-drink-waste-united-kingdom-2021-22"
TRIAL = "https://doi.org/10.1177/0013916519875180"
ALLERGY = "https://pubmed.ncbi.nlm.nih.gov/37269717/"
CALORIES = "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11768065/"
NAMES = {"rules": "Dabba, no AI", "llama3.2:3b": "Llama 3.2 3B, laptop", "qwen2.5:7b": "Qwen 2.5 7B, laptop", "groq/openai/gpt-oss-20b": "gpt-oss 20B, cloud", "groq/openai/gpt-oss-120b": "gpt-oss 120B, cloud"}
ORDER = list(NAMES)


@lru_cache(maxsize=1)
def results() -> tuple[list, dict]:
    def read(name, empty):
        f = C.DATA / name
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else empty
    rows = [r for r in read("benchmark.json", {"rows": []})["rows"] if r["model"] in NAMES]
    return sorted(rows, key=lambda r: ORDER.index(r["model"])), read("impact.json", {})


def link(url: str, text: str) -> str:
    return f"<a href='{url}' target='_blank' rel='noopener'>{e(text)}</a>"


def bar(label: str, n: float, of: float, text: str, colour: str) -> str:
    return f"<div class='row'><span>{e(label)}</span><span class='track'><span class='bar' style='width:{72 * n / of if of else 0:.1f}%;--c:{colour}'></span><b>{e(text)}</b></span></div>"


def render() -> None:
    rows, impact = results()
    stage(
        "<div class='split' style='margin-top:1.4rem'><div><div class='huge'>60%</div></div><div class='prose'>"
        "<h2>of wasted food is wasted at home.</h2>"
        f"<p>That was 631 million tonnes in 2022, about 79 kg for every person on earth ({link(UNEP, 'UNEP Food Waste Index, 2024')}).</p>"
        f"<p>And it is rarely about taste. In UK homes, nearly 40% of the edible food thrown out simply <b>was not used in time</b>. It costs a family of four about £1,000 a year ({link(WRAP, 'WRAP, 2025')}).</p>"
        "<p>So the question that matters at six o'clock is not “what do I fancy?” It is “what do I have, what is about to turn, and what can everyone at this table eat?”</p></div></div>", "why_problem")

    stage("<h2>Why not just ask a chatbot?</h2>"
          "<div class='facts' style='margin-bottom:2.6rem'>"
          f"<div style='max-width:24rem'><b>Almond milk</b><span>turned up in a nut-free menu when researchers asked ChatGPT for 56 allergy diets ({link(ALLERGY, 'Niszczota and Rybicka, 2023')})</span></div>"
          f"<div style='max-width:24rem'><b>1 in 2</b><span>Gemini diet plans missed their calorie target by more than 20%. ChatGPT 4.0 came closest ({link(CALORIES, 'Nutrients, 2025')}, 30 plans)</span></div></div>", "why_chatbot")
    if any(r["alone"] for r in rows):
        benchmark(rows)
    if impact:
        saved(impact)
    limits(rows)


def benchmark(rows: list) -> None:
    models = [r for r in rows if r["alone"]]
    n = models[0]["alone"]["n"]
    us = next((r["inside"] for r in rows if r["model"] == "rules"), None)
    bars = ""
    for r in models:
        a, b = r["alone"], r["inside"]
        bars += bar(NAMES[r["model"]], a["clean"], a["n"], f"{a['clean']} of {a['n']}", "#A8345F") + bar("the same model in Dabba", b["clean"], b["n"], f"{b['clean']} of {b['n']}", "#006B47")
    stage(f"<h2>So we tested it.</h2><p style='margin:.7rem 0 1rem'>{n} made-up homes with real limits: allergies, diets, one to three ways to cook, a shelf where a third of the food is off limits to somebody. "
          "Each model had to make one dinner from the shelf alone. A separate checker that shares no code with Dabba read every ingredient and every step. "
          f"A dinner counts if it breaks no limit.</p><div class='bars' style='margin-bottom:1.6rem'>{bars}"
          + (bar("Dabba with no AI", us["clean"], us["n"], f"{us['clean']} of {us['n']}", "#1C3FAA") if us else "") + "</div>", "why_bars")

    def cells(x):
        return "".join(f"<td class='n'>{x[k]}</td>" for k in ("allergen", "diet", "missing", "tool", "amount")) + f"<td class='n'>{x['n'] - x['answered']}</td><td class='n'>{x['seconds']:.1f} s</td>"
    body = ""
    for r in rows:
        if r["alone"]:
            body += f"<tr><td>{e(NAMES[r['model']])}, on its own</td>{cells(r['alone'])}</tr><tr class='us'><td>{e(NAMES[r['model']])}, in Dabba</td>{cells(r['inside'])}</tr>"
        else:
            body += f"<tr class='us'><td>{e(NAMES[r['model']])}</td>{cells(r['inside'])}</tr>"
    stage("<div class='scroll'><table><tr><th>Dinners with a problem</th><th class='n'>Allergen</th><th class='n'>Diet</th><th class='n'>Not at home</th><th class='n'>Missing tool</th><th class='n'>Absurd amount</th>"
          f"<th class='n'>No dinner</th><th class='n'>Typical time</th></tr>{body}</table></div>", "why_table")

    off = [(NAMES[r["model"]], r["alone"]["kcal_off"], r["alone"]["kcal_n"]) for r in models if r["alone"]["kcal_off"] is not None]
    if off:
        top = max(x for _, x, _ in off)
        stage("<h2 style='margin-top:3rem'>Models guess calories.</h2><p style='margin:.7rem 0 0'>We added up each model's own ingredient list from USDA data and compared it with the number it claimed. "
              "Dabba never shows a guess: it does the adding up.</p><div class='bars' style='margin:1.2rem 0 1rem'>"
              + "".join(bar(m, x, top, f"typically {x:.0%} off ({k} dishes)", "#D92B1A") for m, x, k in off) + "</div>", "why_kcal")


def saved(i: dict) -> None:
    a, b, c = i["dabba"], i["fancy"], i.get("coverage", {})
    less = 1 - a["lost"] / b["lost"]
    stage(
        "<div class='split' style='margin-top:3.4rem'><div class='prose'><h2>Planning by date helps.</h2>"
        f"<p>{i['homes']} simulated homes cooked breakfast and dinner for {i['days']} days, twice: once with Dabba's plan, once picking any dish they could make. Same shelf, same rules, same cookbook.</p>"
        f"<p>Planning by date threw away <b>{less:.0%} less</b> of the food that was about to turn, and bought {b['bought'] - a['bought']:.1f} fewer things.</p>"
        f"<p>A simulation shows what is possible, not what people do. But people can change: in a randomised trial in London, Ontario, homes given simple planning help cut food waste by 31% ({link(TRIAL, 'van der Werf and others')}). That trial did not test Dabba.</p></div>"
        "<div class='bars'>" + bar("At risk in five days", a["at_risk"], a["at_risk"], f"{a['at_risk']} g", "#FFB21A") + bar("Lost, cooking whatever", b["lost"], a["at_risk"], f"{b['lost']} g", "#A8345F")
        + bar("Lost, with Dabba", a["lost"], a["at_risk"], f"{a['lost']} g", "#006B47") + "</div></div>"
        + (f"<div class='facts'><div style='max-width:26rem'><b>{c['with_improvising']} of {c['homes']}</b><span>random homes get a dinner without buying anything. The cookbook alone manages {c['cookbook']}. "
           "The rest come from Dabba improvising with your shelf, no AI involved.</span></div></div>" if c else ""), "why_saved")


def limits(rows: list) -> None:
    done = X.doc()["cooked"]
    mine = sum(x["rescued"] for x in done)
    heard = next((r["notes_unseen"] for r in rows if r["model"] == "rules"), None)
    stage(
        (f"<div class='note' style='margin:2rem 0'><b>Your kitchen so far:</b> {len(done)} dish{'es' if len(done) != 1 else ''} cooked, {mine:.0f} g of food used within three days of its date.</div>" if done else "")
        + "<h2 style='margin-top:2.6rem'>What it cannot do.</h2><ul class='prose' style='margin:1rem 0 0;padding-left:1.2rem;max-width:68ch;font-size:1.12rem'>"
        "<li><b>It cannot read a label.</b> Brands differ. With an allergy, check every packet, and do not rely on any app for a severe one.</li>"
        f"<li><b>It knows {len(C.ingredients())} foods.</b> Anything else is reported as unknown, never guessed.</li>"
        "<li><b>Dates are estimates</b> until you set them. Trust your nose, and throw out what smells wrong.</li>"
        + (f"<li><b>Without AI it misses some hints.</b> On {heard['n']} kitchen notes it had never seen, it found {heard['recall']:.0%} of the foods but only {heard['caught']} of {heard['soon']} hints that something was about to turn. Tap a food to set its date.</li>" if heard else "")
        + "<li><b>Recipes were written for this app and checked by rules,</b> not cooked in a test kitchen. Improvised and invented dishes need tasting as you go.</li>"
        "<li><b>The benchmark is small</b> and uses invented homes. The code and every raw answer are in the repository, so you can run it again.</li>"
        f"<li><b>Calories come from {link('https://fdc.nal.usda.gov/', 'USDA FoodData Central')}</b> for raw ingredients. Your pan, your portion and your brand will differ.</li></ul>", "why_limits")
