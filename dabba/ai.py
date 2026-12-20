"""Optional helper model. Dabba plans, swaps and checks safety without it.

Any OpenAI-compatible server works: Ollama or LM Studio on this computer, OmniRoute or another gateway, or a cloud
provider with the visitor's own key. A model may *read* messy text, *invent* a dish and *answer* questions. It never
decides whether something is safe, what a dish contains or how many calories it has: every ingredient it names must be
one the rules already allowed, and nutrition is computed from USDA data afterwards.
"""
from __future__ import annotations

import json
import math
import os
import re
import urllib.request
from dataclasses import replace
from typing import Any, Iterator

from . import catalog as C
from . import engine as E
from . import pantry as P
from .config import hosted

LOCAL = {
    "ollama": ("Ollama, on this computer", "http://127.0.0.1:11434/v1", False),
    "lmstudio": ("LM Studio, on this computer", "http://127.0.0.1:1234/v1", False),
    "omniroute": ("OmniRoute or another gateway", "http://127.0.0.1:20128/v1", True),
}
CLOUD = {
    "openai": ("OpenAI", "https://api.openai.com/v1", True),
    "gemini": ("Google Gemini", "https://generativelanguage.googleapis.com/v1beta/openai", True),
    "groq": ("Groq", "https://api.groq.com/openai/v1", True),
    "openrouter": ("OpenRouter", "https://openrouter.ai/api/v1", True),
}


class Unavailable(RuntimeError):
    """The model could not be reached."""


class Unusable(ValueError):
    """The model answered, but the answer did not pass the checks."""


def providers() -> dict:
    """Hosted, only fixed cloud addresses: a free-text address would let a visitor aim our server at private networks."""
    return CLOUD if hosted() else {**LOCAL, **CLOUD}


def defaults() -> dict:
    """Pick the connection up from the environment. Ignored when hosted, so visitors can never spend the owner's key."""
    none = {"provider": "", "base_url": "", "model": "", "key": ""}
    if hosted():
        return none
    e = os.environ.get
    if url := e("DABBA_BASE_URL") or e("OMNIROUTE_BASE_URL"):
        return {"provider": "omniroute", "base_url": url, "model": e("DABBA_MODEL") or e("OMNIROUTE_CHAT_MODEL") or "",
                "key": e("DABBA_API_KEY") or e("OMNIROUTE_API_KEY") or ""}
    if e("OPENAI_API_KEY"):
        return {"provider": "openai", "base_url": "", "model": e("DABBA_MODEL") or "", "key": e("OPENAI_API_KEY")}
    return none


def address(cfg: dict) -> str:
    book = providers()
    if cfg.get("provider") not in book:
        raise Unavailable("Choose where the model runs first.")
    url = book[cfg["provider"]][1]
    if cfg["provider"] in LOCAL and cfg.get("base_url"):
        url = cfg["base_url"].strip()
        if not re.match(r"https?://", url):
            raise Unavailable("The address must start with http:// or https://")
    return url.rstrip("/").replace("://localhost", "://127.0.0.1")  # Windows stalls about 2 s trying IPv6 first


def key_for(cfg: dict) -> str:
    """The key typed in the app, or this computer's own, which only ever goes to the address it was set up for and is never shown in a browser."""
    if cfg.get("key"):
        return cfg["key"]
    d = defaults()
    return d["key"] if d["key"] and cfg.get("provider") == d["provider"] and address(cfg) == address(d) else ""


def _client(cfg: dict, timeout: float):
    from openai import OpenAI
    return OpenAI(base_url=address(cfg), api_key=key_for(cfg) or "local", timeout=timeout, max_retries=0)


def _plain(e: Exception) -> str:
    code = getattr(e, "status_code", None)
    return {401: "The key was not accepted.", 403: "The key may not use this model.", 404: "That model or address was not found.",
            429: "The provider says: too many requests, or no credit left."}.get(
        code, "The model did not answer." if code is None else f"The model server failed (HTTP {code}).")


def models(cfg: dict) -> list[str]:
    try:
        if cfg["provider"] == "ollama":
            with urllib.request.urlopen(address(cfg).removesuffix("/v1") + "/api/tags", timeout=3) as r:
                return sorted(m["name"] for m in json.loads(r.read()).get("models", []))
        names = sorted(m.id.removeprefix("models/") for m in _client(cfg, 8).models.list().data)
        return [n for n in names if not re.search(r"embed|whisper|tts|image|audio|realtime|moderation|transcribe|guard|veo|sora|dall", n)] or names
    except Unavailable:
        raise
    except Exception as e:
        raise Unavailable(_plain(e)) from e


def _visible(raw: str) -> str:
    """Drop the <think> preamble some models send inline, even while it is still arriving."""
    t = raw.lstrip()
    if "<think>".startswith(t[:7]):
        return t.split("</think>", 1)[1].lstrip() if "</think>" in t else ""
    return raw


def _args(cfg: dict, system: str, user: str, limit: int, temperature: float) -> dict:
    kw: dict[str, Any] = {"model": cfg["model"], "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if cfg["provider"] == "openai":
        return {**kw, "max_completion_tokens": limit * 3}  # room for hidden reasoning; some models refuse a temperature
    return {**kw, "max_tokens": limit if cfg["provider"] in ("ollama", "lmstudio") else limit * 3, "temperature": temperature}  # hidden reasoning counts


def ask(cfg: dict, system: str, user: str, schema: dict | None = None, limit: int = 900, temperature: float = .3, timeout: float = 90) -> str:
    from openai import BadRequestError
    if not cfg.get("model"):
        raise Unavailable("Choose a model first.")
    formats = [{"type": "json_schema", "json_schema": {"name": "reply", "strict": True, "schema": schema}}, {"type": "json_object"}, None] if schema else [None]
    for n, f in enumerate(formats):  # step down for servers without schema support
        try:
            r = _client(cfg, timeout).chat.completions.create(**_args(cfg, system, user, limit, temperature), **({"response_format": f} if f else {}))
        except BadRequestError as e:
            if n == len(formats) - 1:
                raise Unavailable(_plain(e)) from e
            continue
        except Unavailable:
            raise
        except Exception as e:
            raise Unavailable(_plain(e)) from e
        text = _visible((r.choices[0].message.content or "") if r.choices else "").strip()
        if not text:
            raise Unusable("the model sent an empty reply.")
        text = re.sub("[\u2010-\u2013]", "-", re.sub("[\u00a0\u2009\u202f]", " ", text))  # special hyphens and spaces would slip past the name checks
        return text
    raise Unavailable("The model did not answer.")


def ask_json(cfg: dict, system: str, user: str, schema: dict, **kw) -> dict:
    text = ask(cfg, system + "\nReply with one JSON object and nothing else.", user, schema, **kw)
    try:
        data = json.loads(text[text.index("{"):text.rindex("}") + 1])
    except ValueError as e:
        raise Unusable("the model did not return usable JSON.") from e
    return data


STR, NUM = {"type": "string"}, {"type": "number"}


def _obj(**p) -> dict:
    return {"type": "object", "properties": p, "required": list(p), "additionalProperties": False}


def _arr(item: dict) -> dict:
    return {"type": "array", "items": item}


def _num(v) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def _list(v) -> list:
    return v if isinstance(v, list) else []


# ---------------------------------------------------------------- reading a shelf
def read_shelf(cfg: dict, text: str, today) -> tuple[dict, list[str]]:
    """Messy kitchen notes to shelf entries. Names go through the same catalogue lookup as typed text."""
    system = ("List every food the person says they HAVE at home. Leave out food they say they do not have, have finished, or still need to buy. "
              "For each: name (plain food name), grams (best estimate of the total weight), days_left "
              "(1 if they say it is old, soft, wilting or must be used soon, a number if they give one, otherwise -1).")
    raw = ask_json(cfg, system, text[:1500], _obj(items=_arr(_obj(name=STR, grams=NUM, days_left=NUM))), limit=1200, temperature=0)
    found, unknown = {}, []
    for x in _list(raw.get("items")):
        if not isinstance(x, dict) or not isinstance(x.get("name"), str):
            continue
        hit = P.find(x["name"].replace("_", " "))
        if not hit:
            unknown.append(x["name"][:40])
            continue
        i, g, d = hit[0], _num(x.get("grams")), _num(x.get("days_left"))
        g = g if g and 1 <= g <= 10000 else P.typical(i)
        days = int(d) if d is not None and 0 <= d <= 60 and C.get(i).days else None
        found[i] = {"g": g + found.get(i, {}).get("g", 0), "by": P.shelf_life(i, today, days)}
    return found, unknown


# ---------------------------------------------------------------- inventing a dish
STYLE = {"rice": "bowl rice #FFFDF5", "noodles": "bowl noodles #D9A04A", "pasta": "bowl pasta #F3C64E", "curry": "karahi curry #C75A1E",
         "soup": "bowl soup #E08A3C", "salad": "bowl salad #8FC65A", "traybake": "plate traybake #D98F3F", "eggs": "plate omelette #F8C83C",
         "flatbread": "plate flatbread #E0B05A", "toast": "plate toast #D69A55", "porridge": "bowl porridge #F0E1C2", "stir-fry": "plate hash #C98A3A"}
NEEDS = {"oven": r"\boven\b|\broast(?!ed)|\bbake\b", "blender": r"\bblend(?:er)?\b", "microwave": r"\bmicrowave", "airfryer": r"\bair ?fry",
         "hob": r"\bhob\b|\bfrying pan|\bsaucepan|\bskillet|\bwok\b|\bsimmer|\bsaut[eé]|\bstir[- ]?fry|\bboil (?:the |some |your )?(?!the |some |your |water|kettle)[a-z]|\bto (?:a|the) boil\b"}
MOST = {"salt": 4, "butter": 30, "ghee": 30, "vegetable_oil": 30, "olive_oil": 30}  # grams a person, where the aisle rule below is too loose


def larder(shelf: dict, rules: E.Rules, today) -> dict[str, float]:
    """What is at home and safe for everyone at the table, in grams."""
    home = {i: E.grams_at_home(i, shelf, rules, today) for i in (*shelf, *rules.staples) if E.allowed(i, rules)}
    return {i: g for i, g in home.items() if g >= 3}


def invent(cfg: dict, shelf: dict, rules: E.Rules, today, wish: str = "", meal: str = "D") -> tuple[C.Recipe, dict]:
    """A new dish from this shelf. Returns (recipe, {"why", "claimed_kcal", "fixed"}). Raises Unusable if it cannot be made safe."""
    stock = larder(shelf, rules, today)
    if len([i for i in stock if i not in rules.staples]) < 2:
        raise Unusable("there is too little on the shelf to invent something. Add a few more foods first.")
    can_buy = min(E.MODES[rules.mode][1], 3)
    extra = [i for i in C.ingredients() if i not in stock and E.allowed(i, rules)] if can_buy else []

    def left(i):
        d = E.days_left(shelf.get(i, {}), today)
        return 99 if d is None else d

    lines = [f"{i}: {'plenty' if math.isinf(stock[i]) else f'{stock[i]:.0f} g'}" + (f", USE FIRST, {left(i)} day(s) left" if left(i) <= 3 else "")
             for i in sorted(stock, key=left)]
    tools = sorted(rules.tools) or ["none"]
    system = (
        "You are a resourceful home cook. Invent ONE realistic dish a tired person would be glad to eat. Use only ingredient ids from the lists given, "
        "spelled exactly. Lean on what must be used first. Weights are raw grams for the whole dish. Every ingredient you mention in the steps must be in "
        "your ingredient list. Steps: 3 to 6, one action each, plain words, with heat and times like (5 min). Never use em dashes.")
    user = ("At home:\n" + "\n".join(lines) + (f"\n\nMay also buy up to {can_buy} of: {', '.join(extra)}" if extra else "\n\nNothing can be bought.")
            + f"\n\nServes {rules.people}. Meal: {C.MEALS[meal]}. Tools: {', '.join(tools)} and nothing else{f" (no {', '.join(t for t in NEEDS if t not in rules.tools)})" if set(NEEDS) - rules.tools else ""}. At most {rules.max_minutes} minutes. Diet: {C.DIETS[rules.diet][0]}."
            + (f" Never: {', '.join(C.ALLERGENS[a] for a in sorted(rules.avoid))}." if rules.avoid else "")
            + (f"\nThey would like: {wish[:300]}" if wish else ""))
    schema = _obj(name=STR, cuisine=STR, why=STR, style={"type": "string", "enum": list(STYLE)}, minutes=NUM,
                  tools=_arr({"type": "string", "enum": tools}), ingredients=_arr(_obj(id={"type": "string", "enum": [*stock, *extra]}, grams=NUM)),
                  steps=_arr(STR), kcal_per_person=NUM)
    problem = ""
    for _ in range(2):  # one second chance, told exactly what was wrong
        note = f"\n\nYour last try was rejected: {problem} Fix that." if problem else ""
        try:
            raw = ask_json(cfg, system, user + note, schema, limit=1100, temperature=.6)
            return accept(raw, stock, set(extra), rules, meal, can_buy, shelf, today)
        except Unusable as e:
            problem = str(e)
    raise Unusable(problem)


def accept(raw: dict, stock: dict, extra: set, rules: E.Rules, meal: str, can_buy: int, shelf: dict, today) -> tuple[C.Recipe, dict]:
    """The gate between a model's idea and the kitchen."""
    food, fixed, grams = C.ingredients(), [], {}
    for x in _list(raw.get("ingredients")):
        if not isinstance(x, dict):
            continue
        i, g = str(x.get("id")), _num(x.get("grams"))
        if i not in food:
            hit = P.find(i.replace("_", " "))
            i = hit[0] if hit else i
        if i not in stock and i not in extra:
            raise Unusable(f"it used {i[:40]}, which is not available or not allowed.")
        if not g or g <= 0:
            continue
        per_head = MOST[i] if i in MOST else 600 if i in ("water", "stock") else {"spices": 5, "basics": 30}.get(food[i].aisle, 350)
        cap = min(stock.get(i, math.inf), per_head * rules.people)
        if g > cap * 1.02:
            fixed.append(f"{food[i].name} cut from {g:.0f} g to {cap:.0f} g")
            g = cap
        grams[i] = min(cap, grams.get(i, 0) + g)
    bought = [i for i in grams if i not in stock]
    if len(bought) > can_buy:
        raise Unusable(f"it needs {len(bought)} things from the shop, the limit is {can_buy}.")
    solid = {i: g for i, g in grams.items() if i not in rules.staples and i not in ("water", "stock")}
    if len(solid) < 2 or sum(solid.values()) < 100 * rules.people:
        raise Unusable("it is not a full dish: use at least two real ingredients and enough food for everyone.")

    steps = [re.sub(r"^\s*(?:step\s*)?\d+\s*[.):]\s*", "", s, flags=re.I).replace("\u2014", ",").strip()[:400]
             for s in _list(raw.get("steps")) if isinstance(s, str) and s.strip()][:8]
    if len(steps) < 2:
        raise Unusable("it has no usable steps.")
    linked = [_link(s, grams) for s in steps]
    rest = " ".join(re.sub(r"\{\w+\}", " ", s) for s in linked).lower()
    rest = re.sub(r"\btoast(?= (?:the|them|it|until|for|in|lightly|whole|and|\())", " ", rest)  # a verb here, not bread
    rest = re.sub(r"\bmince(?= (?:the|garlic|ginger|onion|and|finely|it|them)\b|\s{2,})", " ", rest)  # a verb here, not meat
    for alias, i in C.aliases().items():
        if i in grams or len(alias) < 3 or i in ("water", "salt") or not re.search(rf"\b{re.escape(alias)}\b", rest):
            continue
        if not E.allowed(i, rules):
            raise Unusable(f"a step uses {alias}, which is not allowed here.")
        if food[i].aisle not in ("basics", "spices") and not any(alias in food[j].name for j in grams):  # "tofu" is fine when smoked tofu is listed
            raise Unusable(f"a step uses {alias}, which is not in its ingredient list.")
    name = re.sub(r"[^\w\s,&'()-]", "", str(raw.get("name") or "")).strip()[:60] or "Shelf special"
    for alias, i in C.aliases().items():
        if len(alias) > 3 and i not in grams and not E.allowed(i, rules) and re.search(rf"\b{re.escape(alias)}\b", name.lower()):
            raise Unusable(f"it is named after {alias}, which is not allowed here.")

    text = " ".join(steps).lower()
    need = frozenset(t for t, rx in NEEDS.items() if re.search(rx, text))
    if need - rules.tools:
        raise Unusable(f"it needs a tool that is not in this kitchen: {', '.join(C.TOOLS[t].lower() for t in sorted(need - rules.tools))}.")
    used = need | frozenset(t for t in _list(raw.get("tools")) if t in rules.tools)
    m = _num(raw.get("minutes"))
    minutes = int(min(max(m, 5), 180)) if m else 30
    vessel, base, colour = STYLE.get(str(raw.get("style")), STYLE["stir-fry"]).split()
    shown = [i for i in sorted(solid, key=lambda i: -solid[i]) if food[i].glyph != "none"][:5]
    r = C.Recipe("ai_" + (re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:48] or "dish"), name, str(raw.get("cuisine") or "House")[:30], (meal,),
                 1 if minutes <= 20 else 2, min(minutes, 25), minutes, (used,), vessel, base, colour, tuple(shown),
                 tuple(C.Line(i, round(g * 2 / rules.people, 1)) for i, g in grams.items()), tuple(linked), by_ai=True)  # stored for two, like every recipe
    d = E.resolve(r, shelf, replace(rules, mode="shop", max_minutes=999, max_level=3, cuisines=frozenset()), today)
    if d is None or E.unsafe(d["lines"], rules):
        raise Unusable("it did not pass the safety check.")
    return r, {"why": str(raw.get("why") or "").replace("\u2014", ",")[:300], "claimed_kcal": _num(raw.get("kcal_per_person")), "fixed": fixed}


def _link(step: str, grams: dict) -> str:
    """Put {id} where a step names one of its ingredients, so amounts and later swaps show up in the text."""
    step = step.replace("{", "").replace("}", "")
    names = [(i, i) for i in grams if "_" in i] + sorted(((n, i) for n, i in C.aliases().items() if i in grams and len(n) > 2), key=lambda t: -len(t[0]))
    for n, i in names:
        step = re.sub(rf"(?<![\w{{])(?:{re.escape(n)})(?:e?s)?(?![\w}}])", "{" + i + "}", step, flags=re.I)
    return step


# ---------------------------------------------------------------- help while cooking
def answer(cfg: dict, dish: dict, rules: E.Rules, question: str) -> Iterator[str]:
    """Cook-along help about one dish, streamed."""
    if not cfg.get("model"):
        raise Unavailable("Choose a model first.")
    r = dish["recipe"]
    system = (
        "You help someone who is cooking right now. Answer in at most 70 words, plain and practical, no lists, no em dashes. Stick to this dish. "
        "Any food you suggest must respect the limits below. If unsure whether food is safe to eat, say to throw it out.\n"
        f"Dish: {r.name}. Ingredients: " + ", ".join(f"{C.get(l['id']).name} {l['g']:.0f} g" for l in dish["lines"] if l["state"] != "skip")
        + ". Steps: " + " ".join(re.sub(r"\{(\w+)\}", lambda m: C.get(m[1]).name, s) for s in dish["steps"])
        + f"\nLimits: diet {C.DIETS[rules.diet][0]}; never {', '.join(C.ALLERGENS[a] for a in sorted(rules.avoid)) or 'nothing'}; tools {', '.join(sorted(rules.tools))}.")
    raw, shown = "", 0
    try:
        for c in _client(cfg, 60).chat.completions.create(stream=True, **_args(cfg, system, question[:500], 260, .3)):
            if c.choices and c.choices[0].delta and c.choices[0].delta.content:
                raw += c.choices[0].delta.content
                text = _visible(raw).replace("\u2014", ",")
                if len(text) > shown:
                    yield text[shown:]
                    shown = len(text)
    except Unavailable:
        raise
    except Exception as e:
        raise Unavailable(_plain(e)) from e
