"""Shared LLM client wired to any OpenAI-compatible endpoint.

Default config points to 9router (self-hosted gateway) which routes to
Xiaomi MiMo V2.5 Pro as a fallback model behind Claude Opus.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

from openai import OpenAI


@dataclass
class LLMConfig:
    base_url: str
    api_key: str
    model: str

    @classmethod
    def from_env(cls) -> "LLMConfig":
        return cls(
            base_url=os.environ.get("LLM_BASE_URL", "https://9router.agentpenguin.xyz/v1"),
            api_key=os.environ.get("LLM_API_KEY", ""),
            model=os.environ.get("LLM_MODEL", "AGENTPROMAX"),
        )


class LLM:
    """Thin wrapper over the OpenAI SDK for chat + JSON responses."""

    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig.from_env()
        if not self.config.api_key:
            raise RuntimeError("LLM_API_KEY is not set. Copy .env.example to .env and fill it in.")
        self.client = OpenAI(base_url=self.config.base_url, api_key=self.config.api_key)

    def chat(self, system: str, user: str, *, temperature: float = 0.2) -> str:
        response = self.client.chat.completions.create(
            model=self.config.model,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return response.choices[0].message.content or ""

    def json(self, system: str, user: str, *, temperature: float = 0.2) -> dict[str, Any]:
        """Force a JSON response. Falls back to a best-effort parse on failure."""
        raw = self.chat(
            system=system + "\n\nRespond with valid JSON only. No prose, no code fences.",
            user=user,
            temperature=temperature,
        )
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.strip("`")
            if raw.lower().startswith("json"):
                raw = raw[4:].strip()
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            start = raw.find("{")
            end = raw.rfind("}")
            if start != -1 and end != -1:
                return json.loads(raw[start : end + 1])
            raise
