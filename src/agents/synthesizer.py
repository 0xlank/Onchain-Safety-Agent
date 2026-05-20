"""Synthesizer — combines decoder + risk + enricher outputs into a final report."""
from __future__ import annotations

from typing import Any

from src.llm import LLM

SYSTEM = """You produce the final user-facing report.
Output structure (markdown):

## Verdict
One line: emoji + verdict label + risk score.

## Plain English
2-4 sentence summary anyone can understand.

## Risk Signals
Bullet list of detected signals, grouped by severity.

## Context
Token name, supply, transfer activity, anything else relevant.

## Disclaimer
Single line: this is signal analysis, not financial advice.

Tone: factual, calm, non-alarmist. Never tell the user to buy or sell."""


def synthesize(
    llm: LLM,
    *,
    target: str,
    decoded: str | None,
    risk: dict[str, Any] | None,
    context: dict[str, Any] | None,
) -> str:
    payload = {
        "target": target,
        "decoded_explanation": decoded,
        "risk_analysis": risk,
        "enriched_context": context,
    }
    return llm.chat(system=SYSTEM, user=f"Generate the final report:\n\n{payload}", temperature=0.3)
