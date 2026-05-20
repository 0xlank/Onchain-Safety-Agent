"""Orchestrator — wires planner + tools + agents into a runnable pipeline."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from src.agents import decoder, enricher, planner, risk_analyzer, synthesizer
from src.llm import LLM
from src.tools import honeypot
from src.tools.explorer import Etherscan
from src.tools.rpc import EthRPC


def analyze(target: str) -> dict[str, Any]:
    """End-to-end pipeline. Returns a dict with plan, raw data, and final report."""
    llm = LLM()
    explorer = Etherscan()
    rpc = EthRPC()

    is_contract: bool | None = None
    if len(target) == 42 and target.startswith("0x"):
        is_contract = rpc.is_contract(target)

    plan = planner.classify(target, is_contract=is_contract)
    if plan.input_type == "unknown":
        return {"plan": plan.__dict__, "error": "Unrecognized input format"}

    result: dict[str, Any] = {"plan": plan.__dict__}

    # === TX HASH ============================================================
    if plan.input_type == "tx_hash":
        tx = explorer.tx_by_hash(target)
        receipt = explorer.tx_receipt(target)
        decoded = decoder.decode(llm, tx, receipt)
        result["raw"] = {"tx": tx, "receipt": receipt}
        result["decoded"] = decoded
        result["report"] = synthesizer.synthesize(
            llm, target=target, decoded=decoded, risk=None, context=None
        )
        return result

    # === WALLET =============================================================
    if plan.input_type == "wallet":
        balance = rpc.get_balance_eth(target)
        history = explorer.tx_history(target, limit=10)
        decoded = (
            decoder.decode(llm, history[0]) if history else "No recent transactions found."
        )
        result["raw"] = {"balance_eth": balance, "history_count": len(history)}
        result["decoded"] = decoded
        result["report"] = synthesizer.synthesize(
            llm,
            target=target,
            decoded=decoded,
            risk=None,
            context={"balance_eth": balance, "tx_count": len(history)},
        )
        return result

    # === TOKEN CONTRACT (parallel agents) ===================================
    source = explorer.contract_source(target)
    transfers = explorer.token_transfers(target, limit=25)
    source_code = source.get("SourceCode", "") if source else ""

    deterministic = risk_analyzer.scan_source(source_code)
    honeypot_data = honeypot.check(target)

    with ThreadPoolExecutor(max_workers=3) as pool:
        f_risk = pool.submit(risk_analyzer.analyze, llm, deterministic, honeypot_data)
        f_ctx = pool.submit(enricher.enrich, source, transfers)
        f_decoded = pool.submit(
            (lambda: decoder.decode(llm, transfers[0]) if transfers else "No recent transfers."),
        )
        risk = f_risk.result()
        ctx = f_ctx.result()
        decoded = f_decoded.result()

    result["raw"] = {
        "source_verified": bool(source_code),
        "transfer_count": len(transfers),
        "honeypot_check": honeypot_data,
        "deterministic_signals": [s.__dict__ for s in deterministic],
    }
    result["risk"] = risk
    result["context"] = ctx
    result["decoded"] = decoded
    result["report"] = synthesizer.synthesize(
        llm, target=target, decoded=decoded, risk=risk, context=ctx
    )
    return result
