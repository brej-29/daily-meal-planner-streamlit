"""The one custom component.

``stage(html, key)`` puts our own markup in the page, paints every ``<canvas data-plate=…>`` in it, runs the step timers,
and reports a click on any ``data-act`` element back to Python. Everything dynamic in the markup must already be escaped.
"""
from __future__ import annotations

import json
from html import escape
from pathlib import Path

import streamlit as st

PAINTER = (Path(__file__).parent / "plate.js").read_text(encoding="utf-8")

JS = PAINTER + r"""
const seen = window.__dabbaSeen ??= new IntersectionObserver((es) => { for (const e of es) if (e.isIntersecting) paintPlate(e.target); }, { rootMargin: "300px" });
const resized = window.__dabbaResized ??= new ResizeObserver((es) => { for (const e of es) if (e.target.dataset.done) paintPlate(e.target); });
const clocks = window.__dabbaClocks ??= {};
const show = (s) => `${Math.floor(s / 60)}:${String(Math.max(0, s % 60)).padStart(2, "0")}`;
function chime() {
  try {
    const a = (window.__dabbaAudio ??= new AudioContext());
    [0, .22, .44].forEach((t, i) => { const o = a.createOscillator(), v = a.createGain(); o.frequency.value = [660, 880, 1175][i]; o.connect(v).connect(a.destination);
      v.gain.setValueAtTime(.0001, a.currentTime + t); v.gain.exponentialRampToValueAtTime(.25, a.currentTime + t + .02); v.gain.exponentialRampToValueAtTime(.0001, a.currentTime + t + .5); o.start(a.currentTime + t); o.stop(a.currentTime + t + .55); });
  } catch (e) {}
}
function tick() {
  let live = false;
  for (const [id, end] of Object.entries(clocks)) {
    const left = Math.ceil((end - Date.now()) / 1000), el = document.querySelector(`[data-clock="${id}"]`);
    if (left <= 0) { delete clocks[id]; chime(); if (el) { el.textContent = "Done"; el.className = "tm done"; } continue; }
    live = true;
    if (el) { el.textContent = show(left); el.className = "tm run"; }
  }
  if (!live) { clearInterval(window.__dabbaTick); window.__dabbaTick = null; }
}
export default function ({ data, parentElement, setTriggerValue }) {
  let root = parentElement.querySelector(":scope > .stage");
  if (!root) {
    root = document.createElement("div"); root.className = "stage"; parentElement.appendChild(root);
    root.addEventListener("click", (e) => {
      const clock = e.target.closest("[data-clock]");
      if (clock) {
        const id = clock.dataset.clock;
        if (clocks[id]) { delete clocks[id]; clock.textContent = clock.dataset.label; clock.className = "tm"; }
        else { clocks[id] = Date.now() + 1000 * +clock.dataset.s; window.__dabbaTick ??= setInterval(tick, 250); tick(); }
        return;
      }
      const el = e.target.closest("[data-act]");
      if (el && root.contains(el)) { el.classList.add("pressed"); root.__send("act", el.dataset.act); if (el.hasAttribute("data-top")) document.querySelector('[data-testid="stMain"]')?.scrollTo({ top: 0 }); }
    });
  }
  root.__send = setTriggerValue;
  if (root.__html !== data.html) { root.innerHTML = data.html; root.__html = data.html; }
  else root.querySelectorAll(".pressed").forEach((x) => x.classList.remove("pressed"));
  root.querySelectorAll("canvas[data-plate]").forEach((c) => { paintPlate(c, true); /* known plates at once, so an update never blinks */ seen.observe(c); resized.observe(c); });
  if (Object.keys(clocks).length) tick();
}
"""

MEMORY_JS = """
export default function ({ data, setStateValue }) {
  const KEY = "dabba-kitchen";
  try {
    if (data.save) localStorage.setItem(KEY, data.save);
    else if (data.forget) localStorage.removeItem(KEY);
    else if (data.ask) setStateValue("kept", localStorage.getItem(KEY) || "none");
  } catch (e) { if (data.ask) setStateValue("kept", "none"); }
}
"""

_stage = st.components.v2.component("dabba_stage", js=JS, isolate_styles=False)
_memory = st.components.v2.component("dabba_memory", js=MEMORY_JS, isolate_styles=False)


def stage(html: str, key: str, on_act=None) -> None:
    """Show markup. ``on_act(str)`` is called before the next run with the clicked element's data-act."""
    key = f"stage_{key}"  # our own session values use plain names such as "dish"
    def relay():
        act = st.session_state[key].get("act")
        if act and on_act:
            on_act(str(act))
    _stage(data={"html": html}, key=key, on_act_change=relay)


def browser_memory(save: dict | None = None, ask: bool = False, forget: bool = False) -> str | None:
    """Keep a visitor's kitchen in their own browser. Returns what was kept once the browser has answered, else None."""
    r = _memory(data={"save": json.dumps(save, ensure_ascii=False) if save else None, "ask": ask, "forget": forget},
                key="memory", on_kept_change=lambda: None, default={"kept": None})
    return r.kept


def e(s) -> str:
    return escape(str(s), quote=True)
