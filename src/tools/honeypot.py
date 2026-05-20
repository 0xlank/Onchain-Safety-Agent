"""Honeypot.is API — quick honeypot detection for Ethereum tokens.

Free public API, no key required. https://honeypot.is/
"""
from __future__ import annotations

from typing import Any

import requests

HONEYPOT_BASE = "https://api.honeypot.is/v2/IsHoneypot"


def check(address: str, *, chain_id: int = 1) -> dict[str, Any]:
    try:
        r = requests.get(HONEYPOT_BASE, params={"address": address, "chainID": chain_id}, timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": str(e)}
