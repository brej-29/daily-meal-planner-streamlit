"""Where am I running, and where may I keep things?"""
from __future__ import annotations

import os
from ipaddress import ip_address
from pathlib import Path

from platformdirs import user_data_dir

ROOT = Path(__file__).resolve().parent.parent


def hosted() -> bool:
    """True on Streamlit Community Cloud (apps run from /mount/src) or with DABBA_HOSTED=1. One process then serves strangers."""
    return os.environ.get("DABBA_HOSTED") == "1" or ROOT.as_posix().startswith("/mount/src")


def stranger(ip: str | None) -> bool:
    """At home there is one kitchen and no login, so only this computer may open it. Streamlit reports none for "localhost"."""
    return bool(ip) and not ip_address(ip).is_loopback and not hosted() and os.environ.get("DABBA_LAN") != "1"


def state_file() -> Path:
    home = Path(os.environ.get("DABBA_HOME") or user_data_dir("Dabba", appauthor=False))
    home.mkdir(parents=True, exist_ok=True)
    return home / "kitchen.json"
