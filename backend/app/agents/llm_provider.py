"""Configurable LLM provider supporting Gemini API with structured JSON outputs."""

import asyncio
import json
import re
from typing import Any, Dict, Optional

import httpx

from app.config.settings import Settings, get_settings
from app.utils.logging_config import setup_logger

logger = setup_logger("researchdesk.agents.llm")


class LLMProvider:
    """Lightweight async LLM client with Gemini support and safe structured JSON parsing."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()

    @property
    def is_available(self) -> bool:
        return self.settings.llm_provider == "gemini" and bool(self.settings.gemini_api_key and self.settings.gemini_api_key.strip())

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        client: Optional[httpx.AsyncClient] = None,
    ) -> Optional[Dict[str, Any]]:
        """Calls Gemini generateContent with JSON response MIME type. Returns None if unavailable or on error."""
        if not self.is_available:
            return None

        api_key = self.settings.gemini_api_key.strip()  # type: ignore[union-attr]
        model = self.settings.gemini_model
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent"
        )

        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 2048,
                "responseMimeType": "application/json",
            },
        }

        owns_client = client is None
        timeout = min(self.settings.request_timeout_seconds, 15)
        http = client or httpx.AsyncClient(timeout=timeout, trust_env=False)
        try:
            async with asyncio.timeout(timeout):
                resp = await http.post(url, json=payload, headers={"x-goog-api-key": api_key})
            resp.raise_for_status()
            data = resp.json()
            text = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
            )
            return self._parse_json_text(text)
        except Exception as exc:
            # Never log URL containing api_key
            logger.warning("Gemini JSON generation failed (%s); using deterministic fallback.", type(exc).__name__)
            return None
        finally:
            if owns_client:
                await http.aclose()

    @staticmethod
    def _parse_json_text(raw: str) -> Optional[Dict[str, Any]]:
        if not raw:
            return None
        cleaned = re.sub(r"^```json\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
        try:
            parsed = json.loads(cleaned)
            return parsed if isinstance(parsed, dict) else {"items": parsed}
        except json.JSONDecodeError:
            return None
