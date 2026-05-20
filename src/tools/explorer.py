"""Etherscan API V2 client — pulls tx history, ABIs, contract source.

Uses Etherscan V2 multichain API. V1 was deprecated in 2026.
Docs: https://docs.etherscan.io/v2-migration
"""
from __future__ import annotations

import os
from typing import Any

import requests

ETHERSCAN_BASE = "https://api.etherscan.io/v2/api"


class EtherscanError(RuntimeError):
    pass


class Etherscan:
    def __init__(self, api_key: str | None = None, *, chain_id: int = 1) -> None:
        self.api_key = api_key or os.environ.get("ETHERSCAN_API_KEY", "")
        self.chain_id = chain_id
        if not self.api_key or self.api_key == "YourApiKeyToken":
            raise EtherscanError(
                "ETHERSCAN_API_KEY is not set. Get a free key at https://etherscan.io/myapikey"
            )

    def _get(self, params: dict[str, Any]) -> dict[str, Any]:
        params["apikey"] = self.api_key
        params["chainid"] = self.chain_id
        r = requests.get(ETHERSCAN_BASE, params=params, timeout=20)
        r.raise_for_status()
        data = r.json()
        if data.get("status") == "0" and data.get("message") not in ("No transactions found", "OK"):
            raise EtherscanError(f"Etherscan: {data.get('message')} — {data.get('result')}")
        return data

    def tx_history(self, address: str, *, limit: int = 25) -> list[dict[str, Any]]:
        data = self._get(
            {
                "module": "account",
                "action": "txlist",
                "address": address,
                "startblock": 0,
                "endblock": 99999999,
                "page": 1,
                "offset": limit,
                "sort": "desc",
            }
        )
        return data.get("result", []) or []

    def token_transfers(self, address: str, *, limit: int = 25) -> list[dict[str, Any]]:
        data = self._get(
            {
                "module": "account",
                "action": "tokentx",
                "contractaddress": address,
                "page": 1,
                "offset": limit,
                "sort": "desc",
            }
        )
        return data.get("result", []) or []

    def contract_abi(self, address: str) -> str | None:
        data = self._get({"module": "contract", "action": "getabi", "address": address})
        result = data.get("result")
        if result == "Contract source code not verified":
            return None
        return result

    def contract_source(self, address: str) -> dict[str, Any]:
        data = self._get({"module": "contract", "action": "getsourcecode", "address": address})
        result = data.get("result", []) or []
        return result[0] if result else {}

    def tx_by_hash(self, tx_hash: str) -> dict[str, Any]:
        data = self._get(
            {"module": "proxy", "action": "eth_getTransactionByHash", "txhash": tx_hash}
        )
        return data.get("result", {}) or {}

    def tx_receipt(self, tx_hash: str) -> dict[str, Any]:
        data = self._get(
            {"module": "proxy", "action": "eth_getTransactionReceipt", "txhash": tx_hash}
        )
        return data.get("result", {}) or {}
