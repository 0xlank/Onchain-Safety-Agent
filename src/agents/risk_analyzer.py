"""Risk analyzer — detects danger patterns in token contracts.

Combines deterministic source-code pattern matching with LLM judgement.
Patterns are conservative: a single hit is a *signal*, not a verdict.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from src.llm import LLM


@dataclass
class RiskSignal:
    name: str
    severity: str  # "info" | "warn" | "danger"
    detail: str


# Source-code red flags. Conservative — many legit contracts hit one of these.
PATTERNS: list[tuple[str, str, str, str]] = [
    ("hidden_mint", "danger", r"\bfunction\s+mint\b", "Has a mint function — supply can be inflated"),
    ("owner_only_transfer", "danger", r"onlyOwner.*transfer|transfer.*onlyOwner", "Transfers gated by owner"),
    ("blacklist", "warn", r"\bblacklist|\b_isBlacklisted\b|isBot", "Blacklist mechanism present"),
    ("max_tx", "info", r"_maxTxAmount|maxTransactionAmount", "Max transaction limit"),
    ("fee_modifier", "warn", r"setFee|setTax|updateTax|setBuyFee|setSellFee", "Owner can change fees"),
    ("trading_toggle", "warn", r"enableTrading|tradingOpen|setTradingEnabled", "Trading can be toggled by owner"),
    ("self_destruct", "danger", r"\bselfdestruct\b", "Contract can be self-destructed"),
    ("proxy_upgrade", "warn", r"upgradeTo\(|_setImplementation", "Upgradeable proxy — logic can change"),
    ("hidden_owner", "warn", r"renounceOwnership", "Has renounceOwnership — verify it was actually called"),
]


def scan_source(source_code: str) -> list[RiskSignal]:
    if not source_code:
        return [RiskSignal("unverified_source", "danger", "Contract source code is NOT verified on Etherscan")]
    signals: list[RiskSignal] = []
    for name, sev, pattern, detail in PATTERNS:
        if re.search(pattern, source_code, flags=re.IGNORECASE):
            signals.append(RiskSignal(name, sev, detail))
    return signals


SYSTEM = """You are a smart-contract risk analyzer.
Given (a) deterministic pattern hits and (b) Honeypot.is response, output a JSON object:

{
  "risk_score": 0-100,
  "verdict": "low_risk" | "medium_risk" | "high_risk" | "honeypot",
  "key_signals": ["short bullet", ...],
  "rationale": "1-2 sentence explanation"
}

Rules:
- A confirmed honeypot from honeypot.is → verdict "honeypot", score >= 90.
- Unverified source + danger patterns → "high_risk".
- Owner can change fees AND trading toggle AND no renounce → "high_risk".
- Single info-level hit on otherwise clean contract → "low_risk".
- Frame as risk SIGNALS, not financial advice."""


def analyze(llm: LLM, signals: list[RiskSignal], honeypot: dict[str, Any]) -> dict[str, Any]:
    payload = {
        "deterministic_signals": [s.__dict__ for s in signals],
        "honeypot_check": honeypot,
    }
    return llm.json(system=SYSTEM, user=f"Analyze:\n\n{payload}")
