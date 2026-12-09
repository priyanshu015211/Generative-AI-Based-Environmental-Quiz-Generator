"""In-memory, topic-scoped tutoring sessions."""
from __future__ import annotations

import uuid
from typing import Any

from src.ai_generation.evs_ai_service import build_tutor_prompt
from src.ai_generation.gemini_client import call_gemini

TUTOR_SESSIONS: dict[str, dict[str, Any]] = {}
MAX_TUTOR_MESSAGES = 20
MAX_TUTOR_SESSIONS = 1000


def ask_tutor(*, learner_id: str, session_id: str | None, context: dict[str, Any], message: str) -> dict[str, Any]:
    if len(message.strip()) < 2:
        raise ValueError("Enter a question with at least two characters.")
    if len(message) > 1200:
        raise ValueError("Keep each tutor message under 1,200 characters.")
    key = session_id or str(uuid.uuid4())
    session = TUTOR_SESSIONS.get(key)
    topic_id = context.get("topic", {}).get("topic_id")
    if session and (session.get("learner_id") != learner_id or session.get("topic_id") != topic_id):
        raise ValueError("This tutor session does not belong to the current learner and topic.")
    if not session:
        if len(TUTOR_SESSIONS) >= MAX_TUTOR_SESSIONS:
            oldest_key = next(iter(TUTOR_SESSIONS))
            TUTOR_SESSIONS.pop(oldest_key, None)
        session = {"learner_id": learner_id, "topic_id": topic_id, "messages": []}
        TUTOR_SESSIONS[key] = session
    if len(session["messages"]) >= MAX_TUTOR_MESSAGES:
        raise ValueError("This tutor session has reached its 20-message limit. Start a new topic conversation.")
    prompt_messages = [*session["messages"], {"role": "user", "content": message.strip()}]
    answer = call_gemini(build_tutor_prompt(context, prompt_messages), temperature=0.35, max_output_tokens=2048)
    session["messages"] = [*prompt_messages, {"role": "assistant", "content": answer}][-20:]
    return {
        "session_id": key, "topic_id": topic_id,
        "answer": answer, "message_count": len(session["messages"]) // 2,
        "sources": context.get("sources", []),
        "retention_note": "Tutor conversation is held in API memory and is cleared when the backend restarts.",
    }


def clear_tutor_sessions_for_learner(learner_id: str) -> int:
    """Remove transient tutor conversations when a parent deletes a learner profile."""
    stale = [key for key, value in TUTOR_SESSIONS.items() if value.get("learner_id") == learner_id]
    for key in stale:
        TUTOR_SESSIONS.pop(key, None)
    return len(stale)
