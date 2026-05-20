"""Enricher — adds token context (name, symbol, supply, holder hints)."""
from __future__ import annotations

from typing import Any


def enrich(source_info: dict[str, Any], transfers: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "name": source_info.get("ContractName") or "Unknown",
        "compiler": source_info.get("CompilerVersion") or "",
        "verified": bool(source_info.get("SourceCode")),
        "proxy": source_info.get("Proxy") in ("1", 1, True),
    }

    if transfers:
        senders = {t.get("from") for t in transfers}
        receivers = {t.get("to") for t in transfers}
        out["recent_transfers"] = len(transfers)
        out["unique_senders"] = len(senders)
        out["unique_receivers"] = len(receivers)
    else:
        out["recent_transfers"] = 0
        out["unique_senders"] = 0
        out["unique_receivers"] = 0

    return out
