import asyncio
import json
import logging
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings

logger = logging.getLogger("speakmate.gemini")


class GeminiError(Exception):
    """Raised when Gemini AI API is unconfigured, rate-limited, or fails."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class GeminiClient:
    """Reusable Google Gemini REST API client with retry, timeout, and JSON support."""

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        max_retries: Optional[int] = None,
    ):
        self.api_key = api_key if api_key is not None else settings.GEMINI_API_KEY
        self.model = model if model is not None else settings.GEMINI_MODEL
        self.timeout_seconds = (
            timeout_seconds if timeout_seconds is not None else settings.GEMINI_TIMEOUT_SECONDS
        )
        self.max_retries = max_retries if max_retries is not None else settings.GEMINI_MAX_RETRIES

    def _ensure_configured(self) -> None:
        key = (self.api_key or "").strip()
        if not key or key == "your_gemini_api_key_here":
            raise GeminiError(
                "Gemini API key is not configured on the backend. Add GEMINI_API_KEY in python_backend/.env.",
                status_code=503,
            )

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.5,
    ) -> Dict[str, Any]:
        """Call Gemini and parse a structured JSON object response."""
        raw_text = await self._call_gemini(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            history=history,
            temperature=temperature,
            json_mode=True,
        )
        return self._parse_json_response(raw_text)

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.7,
    ) -> str:
        """Call Gemini and return plain text."""
        return await self._call_gemini(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            history=history,
            temperature=temperature,
            json_mode=False,
        )

    async def _call_gemini(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]],
        temperature: float,
        json_mode: bool,
    ) -> str:
        self._ensure_configured()

        url = f"{self.BASE_URL}/{self.model}:generateContent"
        contents: List[Dict[str, Any]] = []

        if history:
            for item in history:
                role = "user" if item.get("role") == "user" else "model"
                text = (item.get("text") or "").strip()
                if text:
                    contents.append({"role": role, "parts": [{"text": text}]})

        contents.append({"role": "user", "parts": [{"text": user_prompt}]})

        generation_config: Dict[str, Any] = {
            "temperature": temperature,
            "maxOutputTokens": 1024,
        }
        if json_mode:
            generation_config["responseMimeType"] = "application/json"

        payload: Dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": generation_config,
        }

        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    response = await client.post(
                        url,
                        params={"key": self.api_key},
                        json=payload,
                    )

                if response.status_code == 200:
                    data = response.json()
                    usage = data.get("usageMetadata", {})
                    if usage:
                        logger.info(
                            "Gemini tokens - prompt: %s, candidates: %s, total: %s",
                            usage.get("promptTokenCount"),
                            usage.get("candidatesTokenCount"),
                            usage.get("totalTokenCount"),
                        )
                    candidates = data.get("candidates") or []
                    if not candidates:
                        raise GeminiError("AI returned an empty response. Please try again.")
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if not text:
                        raise GeminiError("AI returned an empty message. Please try again.")
                    return text

                if response.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    await asyncio.sleep(1.0 * (attempt + 1))
                    continue

                if response.status_code == 429:
                    raise GeminiError(
                        "AI rate limit reached. Please wait a few seconds and try again.",
                        status_code=429,
                    )

                detail = response.text[:300]
                raise GeminiError(
                    f"Gemini API error ({response.status_code}): {detail}",
                    status_code=502,
                )
            except httpx.TimeoutException as exc:
                last_error = exc
                if attempt < self.max_retries:
                    await asyncio.sleep(0.5 * (attempt + 1))
                    continue
                raise GeminiError("AI request timed out. Please try again.", status_code=504)
            except GeminiError:
                raise
            except Exception as exc:
                last_error = exc
                if attempt < self.max_retries:
                    await asyncio.sleep(0.5 * (attempt + 1))
                    continue
                raise GeminiError(f"Failed to contact Gemini AI: {exc}", status_code=502)

        raise GeminiError(f"Gemini request failed: {last_error}", status_code=502)

    @staticmethod
    def _parse_json_response(raw_text: str) -> Dict[str, Any]:
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()
        try:
            parsed = json.loads(cleaned)
            if isinstance(parsed, dict):
                return parsed
            return {"data": parsed}
        except json.JSONDecodeError as exc:
            raise GeminiError(f"AI returned invalid JSON format: {exc}", status_code=502)


gemini_client = GeminiClient()
