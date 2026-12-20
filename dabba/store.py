"""One small JSON document per person: shelf, house rules, plan, log, invented dishes.

At home it is a file in the user's data folder. Hosted, the server writes nothing: the document lives in the session and
in the visitor's own browser (see ``ui/stage.py``). API keys are never part of it.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, fields
from datetime import date

from . import catalog as C
from .config import hosted, state_file
from .engine import MODES, Rules

VERSION = 1


def pack_rules(r: Rules) -> dict:
    return {k: sorted(v) if isinstance(v, frozenset) else v for k, v in asdict(r).items()}


def blank() -> dict:
    return {"v": VERSION, "shelf": {}, "rules": pack_rules(Rules()), "cooked": [], "book": [], "ai": {"provider": "", "base_url": "", "model": "", "sees": None},
            "plan": {"days": 3, "meals": ["B", "L", "D"], "start": None, "fixed": {}, "seed": 0, "ban": [], "done": []}}


def rules(doc: dict) -> Rules:
    raw = doc["rules"]
    return Rules(**{f.name: frozenset(raw[f.name]) if isinstance(raw[f.name], list) else raw[f.name] for f in fields(Rules) if f.name in raw})


def _day(v):
    try:
        return date.fromisoformat(v).isoformat()
    except (TypeError, ValueError):
        return None


def _num(v, lo, hi, default):
    return min(hi, max(lo, v)) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else default


def _some(v, allowed):
    return sorted({x for x in v if isinstance(x, str) and x in allowed}) if isinstance(v, list) else None


def _dict(v) -> dict:
    return v if isinstance(v, dict) else {}


def _list(v) -> list:
    return v if isinstance(v, list) else []


def clean(doc) -> dict:
    """Accept a document from disk, a browser or an upload and keep only what makes sense. Anything odd falls back to the default."""
    out, doc, food = blank(), _dict(doc), C.ingredients()
    for i, e in _dict(doc.get("shelf")).items():
        if i in food and isinstance(e, dict) and (g := _num(e.get("g"), 0, 50000, 0)) > 0:
            out["shelf"][i] = {"g": float(g), "by": _day(e.get("by"))}

    r, d = _dict(doc.get("rules")), out["rules"]
    for key, allowed in (("avoid", C.ALLERGENS), ("never", food), ("tools", C.TOOLS), ("cuisines", C.cuisines()), ("staples", C.STAPLES)):
        if (v := _some(r.get(key), allowed)) is not None:
            d[key] = v
    for key, allowed in (("diet", C.DIETS), ("mode", MODES)):
        if isinstance(r.get(key), str) and r[key] in allowed:
            d[key] = r[key]
    for key, lo, hi in (("max_level", 1, 2), ("max_minutes", 5, 60), ("people", 1, 12), ("kcal", 0, 4000)):
        d[key] = int(_num(r.get(key), lo, hi, d[key]))

    p, q = _dict(doc.get("plan")), out["plan"]
    q.update(days=int(_num(p.get("days"), 1, 7, 3)), seed=int(_num(p.get("seed"), 0, 10**6, 0)), start=_day(p.get("start")))
    chosen = _some(p.get("meals"), C.MEALS)
    q["meals"] = [m for m in C.MEALS if m in (chosen or q["meals"])]
    q["fixed"] = {k: v for k, v in _dict(p.get("fixed")).items() if re.fullmatch(r"[0-6][BLDS]", str(k)) and isinstance(v, str)}
    q["ban"] = [b for b in _list(p.get("ban")) if isinstance(b, str)][:200]

    q["done"] = [k for k in _list(p.get("done")) if re.fullmatch(r"0[BLDS]", str(k))]

    out["cooked"] = [{"on": _day(c.get("on")), "name": str(c.get("name", ""))[:80], "rescued": float(_num(c.get("rescued"), 0, 20000, 0)),
                      "bought": int(_num(c.get("bought"), 0, 50, 0))} for c in _list(doc.get("cooked"))[-500:] if isinstance(c, dict) and _day(c.get("on"))]
    out["book"] = [b for b in _list(doc.get("book"))[-40:] if from_json(b)]
    a = _dict(doc.get("ai"))
    out["ai"] = {k: str(a.get(k) or "")[:200] for k in ("provider", "base_url", "model")}
    out["ai"]["sees"] = a.get("sees") if type(a.get("sees")) is bool else None
    return out


def to_json(r: C.Recipe) -> dict:
    return {"id": r.id, "name": r.name, "cuisine": r.cuisine, "meals": list(r.meals), "level": r.level, "hands_on": r.hands_on, "total": r.total,
            "tools": [sorted(t) for t in r.tools], "vessel": r.vessel, "base": r.base, "colour": r.colour, "shown": list(r.shown),
            "lines": [[l.id, l.g, l.optional] for l in r.lines], "steps": list(r.steps)}


def from_json(b) -> C.Recipe | None:
    """An invented dish back from storage, or None if it is not one we would have written."""
    try:
        food = C.ingredients()
        lines = tuple(C.Line(str(i), float(g), False, bool(o)) for i, g, o in b["lines"])
        steps = tuple(str(s)[:600] for s in b["steps"][:12])
        ids = {l.id for l in lines}
        ok = (lines and ids <= set(food) and all(0 < l.g < 3000 for l in lines) and re.fullmatch(r"ai_[a-z0-9_]{1,60}", b["id"])
              and re.fullmatch(r"#[0-9A-Fa-f]{6}", b["colour"]) and b["vessel"] in ("plate", "bowl", "karahi") and re.fullmatch(r"[a-z]{3,12}", b["base"])
              and set(b["shown"]) <= ids and b["tools"] and all(set(t) <= set(C.TOOLS) for t in b["tools"]) and set(b["meals"]) <= set(C.MEALS)
              and set(re.findall(r"\{(\w+)\}", " ".join(steps))) <= ids)
        return C.Recipe(b["id"], str(b["name"])[:80], str(b["cuisine"])[:40], tuple(b["meals"]), min(3, max(1, int(b["level"]))), int(b["hands_on"]),
                        int(b["total"]), tuple(frozenset(t) for t in b["tools"]), b["vessel"], b["base"], b["colour"], tuple(b["shown"]), lines, steps,
                        by_ai=True) if ok else None
    except (KeyError, TypeError, ValueError):
        return None


def book(doc: dict) -> dict[str, C.Recipe]:
    """The printed cookbook plus this kitchen's own invented dishes."""
    return {**C.recipes(), **{r.id: r for b in doc["book"] if (r := from_json(b))}}


def load() -> dict:
    if hosted():
        return blank()
    try:
        return clean(json.loads(state_file().read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return blank()


def save(doc: dict) -> None:
    if hosted():
        return
    f = state_file()
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, f)
