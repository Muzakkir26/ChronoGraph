"""Ollama / Llama 3 HTTP client with JSON parsing and offline-safe error handling."""

from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

DEFAULT_OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
DEFAULT_OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")


def parse_llm_json(raw_text: str) -> dict[str, Any]:
    """Extracts a JSON object from LLM output, stripping optional markdown code fences."""
    if not isinstance(raw_text, str) or not raw_text.strip():
        return {"triples": []}

    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        return {"triples": []}

    if isinstance(parsed, dict) and isinstance(parsed.get("triples"), list):
        return {"triples": parsed["triples"]}
    if isinstance(parsed, list):
        return {"triples": parsed}
    return {"triples": []}


class OllamaClient:
    """Lightweight client for local Ollama chat inference with JSON mode."""

    def __init__(
        self,
        base_url: str = DEFAULT_OLLAMA_URL,
        model: str = DEFAULT_OLLAMA_MODEL,
        timeout_seconds: float = 30.0,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self._http_client = http_client

    def is_available(self) -> bool:
        """Checks whether the local Ollama service is reachable."""
        try:
            if self._http_client is not None:
                resp = self._http_client.get(f"{self.base_url}/api/tags")
            else:
                with httpx.Client(timeout=2.0) as client:
                    resp = client.get(f"{self.base_url}/api/tags")
            return resp.status_code == 200
        except httpx.HTTPError:
            return False

    def generate_triples(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        """Sends extraction prompts to Ollama /api/chat and returns parsed triples."""
        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.0},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        try:
            if self._http_client is not None:
                resp = self._http_client.post(f"{self.base_url}/api/chat", json=payload)
            else:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    resp = client.post(f"{self.base_url}/api/chat", json=payload)

            resp.raise_for_status()
            data = resp.json()
            raw_content = data.get("message", {}).get("content", "")
            parsed = parse_llm_json(raw_content)

            return {
                "success": True,
                "model": self.model,
                "triples": parsed["triples"],
                "error": None,
            }
        except (httpx.HTTPError, ValueError) as exc:
            return {
                "success": False,
                "model": self.model,
                "triples": [],
                "error": str(exc),
            }
