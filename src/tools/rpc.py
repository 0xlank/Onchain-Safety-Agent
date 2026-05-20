"""Ethereum RPC client — minimal JSON-RPC over requests, no heavy deps."""
from __future__ import annotations

import os
from typing import Any

import requests


class EthRPC:
    def __init__(self, url: str | None = None) -> None:
        self.url = url or os.environ.get("ETH_RPC_URL", "https://ethereum-rpc.publicnode.com")

    def _call(self, method: str, params: list[Any]) -> Any:
        payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        r = requests.post(self.url, json=payload, timeout=20)
        r.raise_for_status()
        data = r.json()
        if "error" in data:
            raise RuntimeError(f"RPC error: {data['error']}")
        return data.get("result")

    def is_contract(self, address: str) -> bool:
        code = self._call("eth_getCode", [address, "latest"])
        return bool(code) and code != "0x"

    def get_balance_eth(self, address: str) -> float:
        wei_hex = self._call("eth_getBalance", [address, "latest"])
        wei = int(wei_hex, 16)
        return wei / 1e18

    def latest_block(self) -> int:
        block_hex = self._call("eth_blockNumber", [])
        return int(block_hex, 16)
