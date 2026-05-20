"""Decoder — turns raw transaction data into plain language via LLM."""
from __future__ import annotations

from typing import Any

from src.llm import LLM

SYSTEM = """You translate raw Ethereum transactions into plain English.
Be concise: 1-3 sentences. Mention sender, recipient, value, and what the call likely does.
Never give financial advice. Frame uncertainty explicitly ("appears to", "likely")."""


def decode(llm: LLM, tx: dict[str, Any], receipt: dict[str, Any] | None = None) -> str:
    payload = {"transaction": tx, "receipt": receipt or {}}
    return llm.chat(
        system=SYSTEM,
        user=f"Explain this transaction in plain English:\n\n{payload}",
        temperature=0.2,
    ).strip()
