"""Planner — classifies input and chooses the analysis pipeline."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

InputType = Literal["wallet", "token_contract", "tx_hash", "unknown"]


@dataclass
class Plan:
    input_type: InputType
    target: str
    pipeline: list[str]
    reason: str


_TX_HASH = re.compile(r"^0x[0-9a-fA-F]{64}$")
_ADDRESS = re.compile(r"^0x[0-9a-fA-F]{40}$")


def classify(target: str, *, is_contract: bool | None = None) -> Plan:
    """Heuristic classifier — fast, deterministic. LLM is reserved for analysis."""
    target = target.strip()

    if _TX_HASH.match(target):
        return Plan(
            input_type="tx_hash",
            target=target,
            pipeline=["fetch_tx", "fetch_receipt", "decode", "synthesize"],
            reason="64-char hex hash → transaction lookup pipeline",
        )

    if _ADDRESS.match(target):
        if is_contract is True:
            return Plan(
                input_type="token_contract",
                target=target,
                pipeline=[
                    "fetch_source",
                    "fetch_abi",
                    "fetch_transfers",
                    "honeypot_check",
                    "risk_analyze",
                    "enrich",
                    "synthesize",
                ],
                reason="40-char address with bytecode → token contract risk pipeline",
            )
        if is_contract is False:
            return Plan(
                input_type="wallet",
                target=target,
                pipeline=["fetch_balance", "fetch_history", "decode", "synthesize"],
                reason="40-char address with no bytecode → wallet activity pipeline",
            )
        return Plan(
            input_type="token_contract",
            target=target,
            pipeline=[
                "probe_is_contract",
                "fetch_source",
                "fetch_abi",
                "honeypot_check",
                "risk_analyze",
                "enrich",
                "synthesize",
            ],
            reason="40-char address — probe RPC then branch to contract or wallet pipeline",
        )

    return Plan(
        input_type="unknown",
        target=target,
        pipeline=[],
        reason="Input does not match Ethereum address or tx hash format",
    )
