"""YouTube Data API v3 search with a small in-memory cache."""
from __future__ import annotations

import os
import time
from typing import Any
from urllib.parse import quote_plus

import httpx

SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
CACHE_SECONDS = 6 * 60 * 60


def youtube_is_configured() -> bool:
    return bool(os.getenv("YOUTUBE_API_KEY", "").strip())


def search_evs_videos(topic: str, *, learner_stage: str, max_results: int = 6) -> dict[str, Any]:
    normalized = " ".join(topic.split())
    stage_terms = {
        "EARLY_FOUNDATION": "for primary school children",
        "FOUNDATION": "for upper primary students",
        "MIDDLE": "for middle school students",
        "SECONDARY": "for high school students",
        "SENIOR_SECONDARY": "for senior secondary students",
        "COLLEGE": "for college students",
    }
    query = f"environmental studies {normalized} {stage_terms.get(learner_stage, 'educational explanation')}"
    fallback = f"https://www.youtube.com/results?search_query={quote_plus(query)}"
    api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
    if not api_key:
        return {
            "configured": False, "topic": normalized, "videos": [],
            "fallback_search_url": fallback,
            "message": "YouTube recommendations need a YouTube Data API key. You can still open a YouTube search for this EVS topic.",
        }
    cache_key = f"{normalized.casefold()}::{learner_stage}"
    now = time.time()
    cached = _CACHE.get(cache_key)
    if cached and cached[0] > now:
        return {**cached[1], "cached": True}
    params = {
        "part": "snippet", "q": query, "type": "video", "maxResults": max(1, min(max_results, 10)),
        "safeSearch": "strict", "regionCode": "IN", "relevanceLanguage": "en",
        "videoEmbeddable": "true", "key": api_key,
    }
    try:
        response = httpx.get(SEARCH_URL, params=params, timeout=httpx.Timeout(15.0, connect=5.0))
        response.raise_for_status()
        payload = response.json()
    except httpx.TimeoutException as exc:
        raise RuntimeError("YouTube search timed out. Try again later.") from exc
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 403:
            raise RuntimeError("YouTube API quota or key permissions were rejected. Check Google Cloud API settings.") from exc
        raise RuntimeError(f"YouTube API returned HTTP {exc.response.status_code}.") from exc
    except httpx.HTTPError as exc:
        raise RuntimeError("Could not connect to YouTube. Check the backend network connection.") from exc
    videos = []
    for item in payload.get("items", []):
        video_id = item.get("id", {}).get("videoId")
        snippet = item.get("snippet", {})
        if not video_id:
            continue
        thumbnails = snippet.get("thumbnails", {})
        thumb = thumbnails.get("high") or thumbnails.get("medium") or thumbnails.get("default") or {}
        videos.append({
            "video_id": video_id, "title": snippet.get("title", "Untitled video"),
            "description": snippet.get("description", ""),
            "channel_title": snippet.get("channelTitle", "Unknown channel"),
            "published_at": snippet.get("publishedAt"),
            "thumbnail_url": thumb.get("url"),
            "video_url": f"https://www.youtube.com/watch?v={video_id}",
            "embed_url": f"https://www.youtube-nocookie.com/embed/{video_id}",
        })
    result = {
        "configured": True, "topic": normalized, "videos": videos,
        "fallback_search_url": fallback,
        "message": "Video results use YouTube Data API search with strict safe-search filtering. Review content before recommending it to children.",
        "cached": False,
    }
    _CACHE[cache_key] = (now + CACHE_SECONDS, result)
    return result
