"""Shared Gemini API client for EcoQuiz's server-side EVS AI features."""
from __future__ import annotations

import os
import re
from typing import Any
from urllib.parse import quote

import httpx

GEMINI_MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
_MODEL_PATTERN = re.compile(r"^[A-Za-z0-9._-]{3,100}$")
_TYPE_MAP = {
    "string": "STRING",
    "integer": "INTEGER",
    "number": "NUMBER",
    "boolean": "BOOLEAN",
    "object": "OBJECT",
    "array": "ARRAY",
}


def gemini_is_configured() -> bool:
    return bool(os.getenv("GEMINI_API_KEY", "").strip())


def get_gemini_model() -> str:
    model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
    if not _MODEL_PATTERN.fullmatch(model):
        raise RuntimeError("GEMINI_MODEL contains unsupported characters.")
    return model


def _to_gemini_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Convert the project's small JSON Schema subset to Gemini Schema format."""
    def convert_node(node: Any) -> Any:
        if isinstance(node, list):
            return [convert_node(item) for item in node]
        if not isinstance(node, dict):
            return node
        result: dict[str, Any] = {}
        for key, value in node.items():
            if key == "additionalProperties":
                continue
            if key == "type" and isinstance(value, str):
                result[key] = _TYPE_MAP.get(value.lower(), value.upper())
            elif key == "properties" and isinstance(value, dict):
                result[key] = {name: convert_node(child) for name, child in value.items()}
            elif key == "items":
                result[key] = convert_node(value)
            elif key in {"required", "enum"}:
                result[key] = list(value) if isinstance(value, (list, tuple)) else value
            elif key in {"description", "title", "format", "nullable", "minItems", "maxItems"}:
                result[key] = convert_node(value)
        return result
    return convert_node(schema)


def _extract_text(payload: dict[str, Any]) -> str:
    candidates = payload.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        feedback = payload.get("promptFeedback", {})
        reason = feedback.get("blockReason") if isinstance(feedback, dict) else None
        if reason:
            raise RuntimeError(f"Gemini blocked the request ({reason}). Revise the prompt and try again.")
        raise RuntimeError("Gemini returned no response candidate. Try again with a shorter prompt.")
    first = candidates[0]
    content = first.get("content", {}) if isinstance(first, dict) else {}
    parts = content.get("parts", []) if isinstance(content, dict) else []
    text_parts = [part.get("text", "") for part in parts if isinstance(part, dict) and isinstance(part.get("text"), str)]
    text = "\n".join(part.strip() for part in text_parts if part.strip()).strip()
    if not text:
        reason = first.get("finishReason") if isinstance(first, dict) else None
        raise RuntimeError(f"Gemini returned no text output{f' (finish reason: {reason})' if reason else ''}.")
    return text


def call_gemini(
    prompt: str,
    *,
    json_schema: dict[str, Any] | None = None,
    temperature: float = 0.3,
    max_output_tokens: int = 2048,
) -> str:
    """Call Gemini generateContent. The API key is sent only in a server-side header."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Gemini is not configured. Add GEMINI_API_KEY to the backend .env file and restart FastAPI.")

    model = get_gemini_model()
    generation_config: dict[str, Any] = {
        "temperature": max(0.0, min(float(temperature), 1.0)),
        "maxOutputTokens": max(64, min(int(max_output_tokens), 8192)),
    }
    if json_schema is not None:
        generation_config["responseMimeType"] = "application/json"
        generation_config["responseSchema"] = _to_gemini_schema(json_schema)

    url = f"{GEMINI_MODELS_URL}/{quote(model, safe='')}:generateContent"
    try:
        response = httpx.post(
            url,
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json={
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": generation_config,
            },
            timeout=httpx.Timeout(45.0, connect=10.0),
        )
        response.raise_for_status()
        data = response.json()
    except httpx.TimeoutException as exc:
        raise RuntimeError("Gemini timed out. Try again with a smaller request.") from exc
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status in {401, 403}:
            raise RuntimeError("Gemini rejected the configured API key or its permissions. Check GEMINI_API_KEY in the backend .env file.") from exc
        if status == 429:
            raise RuntimeError("Gemini's rate limit or free-tier quota was reached. Try again later.") from exc
        if status == 404:
            raise RuntimeError(f"Gemini model '{model}' was not found or is unavailable to this API key. Check GEMINI_MODEL in .env.") from exc
        if status == 400:
            raise RuntimeError("Gemini rejected the request format. Check the model configuration and generated response schema.") from exc
        raise RuntimeError(f"Gemini returned HTTP {status}. Check the backend logs and model configuration.") from exc
    except httpx.HTTPError as exc:
        raise RuntimeError("Could not connect to Gemini. Check the backend network connection.") from exc

    return _extract_text(data)
