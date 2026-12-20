"""Dabba: dinner from what you already have.

Run with:  streamlit run app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# Streamlit Cloud pulls new files into a running server, which keeps the old modules in memory. Drop them after an update.
version = max(f.stat().st_mtime_ns for f in (Path(__file__).parent / "dabba").rglob("*.*") if f.suffix != ".pyc")
if getattr(sys.modules.get("dabba"), "version", version) != version:
    for name in [m for m in sys.modules if m.split(".")[0] == "dabba"]:
        sys.modules.pop(name, None)
import dabba  # noqa: E402

dabba.version = version

from dabba.config import ROOT, stranger  # noqa: E402
from dabba.ui import theme  # noqa: E402
from dabba.views import common, cookbook, dish, kitchen, tiffin, why  # noqa: E402

st.set_page_config(page_title="Dabba: dinner from what you have", page_icon=str(ROOT / "static" / "icon.png"), layout="wide", initial_sidebar_state="collapsed")
theme.inject()
if stranger(st.context.ip_address):
    st.error("This Dabba only opens on the computer it runs on. To share it at home, start it with DABBA_LAN=1. On a public server, use DABBA_HOSTED=1.")
    st.stop()
common.start()
common.remember()
common.masthead()
if st.session_state.dish:
    dish.render()
else:
    {"kitchen": kitchen, "tiffin": tiffin, "cookbook": cookbook, "why": why}[st.session_state.page].render()
common.dialogs()
