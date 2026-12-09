"""Create age-aware YouTube search links, optionally phrased by Gemini.

This service does not call the YouTube Data API and does not retrieve or endorse
individual video metadata. It asks Gemini for a concise search phrase when a
Gemini API key is configured, then opens ordinary YouTube search results.
Without Gemini credentials, a deterministic query keeps the feature usable.
"""
from __future__ import annotations

import os
import re
from urllib.parse import quote, quote_plus
from typing import Any

import httpx

GEMINI_MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
MAX_QUERY_LENGTH = 180

STAGE_GUIDANCE = {
    "EARLY_FOUNDATION": "young primary-school children; use very simple, concrete words",
    "FOUNDATION": "primary-school learners; use simple language and familiar examples",
    "MIDDLE": "middle-school learners; use clear explanations and age-appropriate examples",
    "SECONDARY": "secondary-school learners; use accurate school-level environmental science terms",
    "SENIOR_SECONDARY": "senior-secondary learners; use more detailed environmental science terms",
    "COLLEGE": "college learners; use precise environmental science and applied-study terms",
}


def gemini_video_query_is_configured() -> bool:
    return bool(os.getenv("GEMINI_API_KEY", "").strip())


def _fallback_query(topic: str, learner_stage: str, profile_scope: dict[str, Any] | None) -> str:
    audience = STAGE_GUIDANCE.get(learner_stage, "learners")
    scope = profile_scope or {}
    board = scope.get("board_code")
    grade = scope.get("grade_code")
    semester = scope.get("semester")
    profile_terms: list[str] = []
    if board:
        profile_terms.append(str(board))
    if grade:
        profile_terms.append(str(grade).replace("_", " "))
    if semester:
        profile_terms.append(f"college semester {semester}")
    profile = " ".join(profile_terms)
    return " ".join(part for part in [topic, "environmental studies", audience, profile, "educational video India"] if part).strip()[:MAX_QUERY_LENGTH]


def _extract_gemini_text(payload: dict[str, Any]) -> str:
    candidates = payload.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        raise ValueError("Gemini did not return a text candidate.")
    content = candidates[0].get("content", {}) if isinstance(candidates[0], dict) else {}
    parts = content.get("parts", []) if isinstance(content, dict) else []
    text_parts = [part.get("text", "") for part in parts if isinstance(part, dict) and isinstance(part.get("text"), str)]
    text = " ".join(part.strip() for part in text_parts if part.strip()).strip()
    if not text:
        raise ValueError("Gemini returned an empty search phrase.")
    return text


def _sanitize_search_phrase(raw_text: str) -> str:
    """Accept one short search phrase, never a model-supplied URL or video ID."""
    text = raw_text.strip().splitlines()[0].strip()
    text = re.sub(r"^(?:search(?:\s+phrase|\s+query)?|youtube\s+search)\s*:\s*", "", text, flags=re.IGNORECASE)
    text = text.strip(" `\"'“”‘’-*•")
    text = re.sub(r"\s+", " ", text)
    if not text or len(text) < 8 or len(text) > MAX_QUERY_LENGTH:
        raise ValueError("Gemini search phrase is outside the accepted length.")
    if re.search(r"https?://|www\.|youtu\.be|youtube\.com", text, flags=re.IGNORECASE):
        raise ValueError("Gemini returned a URL instead of a search phrase.")
    return text


def _generate_with_gemini(topic: str, learner_stage: str, profile_scope: dict[str, Any] | None) -> str:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Gemini is not configured.")
    model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,100}", model):
        raise ValueError("GEMINI_MODEL contains unsupported characters.")

    stage_guidance = STAGE_GUIDANCE.get(learner_stage, "learners; use clear educational language")
    safe_profile = profile_scope or {}
    prompt = f"""Create one concise YouTube search phrase for an Environmental Studies learning resource.

Learner audience: {stage_guidance}.
Learner's approved academic context: {safe_profile}.
EVS topic: {topic}.

Requirements:
- Keep the exact environmental topic central.
- Include age-appropriate educational wording and, where useful, the learner's board/class or college context.
- Prefer lessons, explainers, animations or demonstrations suitable for the learner stage.
- Do not suggest sensational, frightening or graphic content.
- Do not invent video titles, channel names, video IDs, URLs or claim that you checked a specific video.
- Return ONLY one plain-text search phrase, no quotes, bullets or explanation. Maximum 18 words.
"""
    url = f"{GEMINI_MODELS_URL}/{quote(model, safe='')}:generateContent"
    try:
        response = httpx.post(
            url,
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json={
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 64},
            },
            timeout=httpx.Timeout(20.0, connect=5.0),
        )
        response.raise_for_status()
        payload = response.json()
    except httpx.TimeoutException as exc:
        raise RuntimeError("Gemini search-phrase generation timed out.") from exc
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 401 or exc.response.status_code == 403:
            raise RuntimeError("Gemini rejected the configured API key or its access permissions.") from exc
        if exc.response.status_code == 429:
            raise RuntimeError("Gemini's current rate limit or free-tier quota was reached.") from exc
        raise RuntimeError(f"Gemini returned HTTP {exc.response.status_code} while creating the search phrase.") from exc
    except httpx.HTTPError as exc:
        raise RuntimeError("Could not connect to Gemini. Check the backend network connection.") from exc
    return _sanitize_search_phrase(_extract_gemini_text(payload))


def search_evs_videos(
    topic: str,
    *,
    learner_stage: str,
    profile_scope: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a safe, age-aware YouTube search link (not individual video results)."""
    normalized = " ".join(topic.split())[:240]
    if not normalized:
        raise ValueError("An EVS topic is required to search for learning videos.")

    gemini_configured = gemini_video_query_is_configured()
    if gemini_configured:
        try:
            query = _generate_with_gemini(normalized, learner_stage, profile_scope)
            query_source = "GEMINI"
            message = (
                "Gemini created this age-aware search phrase. EcoQuiz opens YouTube search results directly; "
                "it does not inspect, rank or endorse individual videos. A parent or educator should review results."
            )
        except (RuntimeError, ValueError):
            query = _fallback_query(normalized, learner_stage, profile_scope)
            query_source = "TEMPLATE_FALLBACK"
            message = (
                "Gemini could not create a search phrase right now, so EcoQuiz used a standard age-aware phrase instead. "
                "Review YouTube results before recommending them to children."
            )
    else:
        query = _fallback_query(normalized, learner_stage, profile_scope)
        query_source = "TEMPLATE_FALLBACK"
        message = (
            "A standard age-aware search phrase is ready. Add GEMINI_API_KEY to the backend .env file "
            "to let Gemini tailor the phrase to the learner's topic and level."
        )

    search_url = f"https://www.youtube.com/results?search_query={quote_plus(query)}"
    return {
        "topic": normalized,
        "search_query": query,
        "search_url": search_url,
        "query_source": query_source,
        "gemini_configured": gemini_configured,
        "youtube_data_api_required": False,
        "videos": [],
        "message": message,
    }
