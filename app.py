"""Dabba: dinner from what you already have.

Run with:  streamlit run app.py
"""
from __future__ import annotations

import streamlit as st

from dabba.config import ROOT, stranger
from dabba.ui import theme
from dabba.views import common, cookbook, dish, kitchen, tiffin, why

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
