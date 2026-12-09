import json
from datetime import datetime, timedelta, timezone

import pytest

from src.ai_generation.draft_store import QuestionDraftStore
from src.ai_generation import evs_ai_service
from src.analytics.learning_plan_service import build_personalized_learning_plan
from src.chatbot import evs_tutor_service
from src.video_recommendation import youtube_service


def _context(stage="MIDDLE"):
    return {
        "stage_policy": {
            "learner_stage": stage,
            "label": "Middle school (Classes 6–8)" if stage == "MIDDLE" else "College / university",
            "allowed_difficulties": ["Easy", "Medium"] if stage == "MIDDLE" else ["Easy", "Medium", "Hard"],
            "recommended_question_types": ["MCQ", "True/False", "Scenario-based"],
            "language_guidance": "Use clear, concrete, age-appropriate examples.",
        },
        "profile_scope": {"education_system": "SCHOOL", "board_code": "CBSE", "grade_code": "CLASS_6"},
        "topic": {
            "topic_id": "BIODIVERSITY_HABITATS", "topic_name": "Biodiversity and Habitats",
            "topic_description": "Variety of living things and habitats.",
            "concepts": [{"concept_name": "Biodiversity"}, {"concept_name": "Habitats"}],
        },
        "sources": [{"source_id": "ncert-source", "source_title": "NCERT reference", "source_url": "https://example.com/ncert"}],
        "scope_note": "EVS subset based on the selected verified topic catalogue.",
    }


def _generated(kind="MCQ", answer="A forest"):
    options = ["A forest", "A parking lot", "A shopping mall", "A concrete wall"] if kind != "True/False" else ["True", "False"]
    answer = answer if kind != "True/False" else "True"
    return {
        "question": "Which place can provide a habitat for many different living things?",
        "type": kind, "difficulty": "Easy", "options": options, "answer": answer,
        "explanation": "A forest can provide food, water and shelter for many organisms.",
        "concept": "Habitats", "cognitive_level": "UNDERSTANDING",
    }


def test_question_validator_accepts_valid_stage_appropriate_question():
    result = evs_ai_service.validate_generated_questions(
        {"questions": [_generated()]}, count=1, difficulty="Easy",
        allowed_difficulties=["Easy", "Medium"], allowed_types=["MCQ"], concepts={"Habitats"},
    )
    assert result[0]["concept"] == "Habitats"


def test_question_validator_rejects_question_outside_selected_concepts():
    with pytest.raises(ValueError, match="concept outside"):
        evs_ai_service.validate_generated_questions(
            {"questions": [_generated()]}, count=1, difficulty="Easy",
            allowed_difficulties=["Easy", "Medium"], allowed_types=["MCQ"], concepts={"Biodiversity"},
        )


def test_question_validator_rejects_answer_not_in_options():
    row = _generated()
    row["answer"] = "Something else"
    with pytest.raises(ValueError, match="four options"):
        evs_ai_service.validate_generated_questions(
            {"questions": [row]}, count=1, difficulty="Easy",
            allowed_difficulties=["Easy", "Medium"], allowed_types=["MCQ"], concepts={"Habitats"},
        )


def test_gemini_client_uses_server_key_and_structured_json_schema(monkeypatch):
    from src.ai_generation import gemini_client

    monkeypatch.setenv("GEMINI_API_KEY", "unit-test-gemini-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.8-flash")
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": "{\"questions\": []}"}]}}]}

    def fake_post(url, *, headers, json, timeout):
        captured.update({"url": url, "headers": headers, "body": json})
        return FakeResponse()

    monkeypatch.setattr(gemini_client.httpx, "post", fake_post)
    result = gemini_client.call_gemini("Create EVS questions", json_schema=evs_ai_service.QUESTION_SCHEMA)

    assert result == '{"questions": []}'
    assert captured["url"].endswith("/models/gemini-3.8-flash:generateContent")
    assert captured["headers"]["x-goog-api-key"] == "unit-test-gemini-key"
    assert captured["body"]["generationConfig"]["responseMimeType"] == "application/json"
    schema = captured["body"]["generationConfig"]["responseSchema"]
    assert schema["type"] == "OBJECT"
    assert schema["properties"]["questions"]["type"] == "ARRAY"
    assert "additionalProperties" not in schema


def test_gemini_client_requires_gemini_key(monkeypatch):
    from src.ai_generation.gemini_client import call_gemini

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "this-is-not-a-gemini-key")
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        call_gemini("Explain habitats")


def test_gemini_is_the_configured_provider_for_all_ai_features(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "unit-test-gemini-key")
    assert evs_ai_service.ai_is_configured() is True


def test_prompt_includes_selected_topic_sources_and_stage_guidance():
    prompt = evs_ai_service.build_question_prompt(_context(), difficulty="Easy", question_type="Mixed", count=3)
    assert "Middle school" in prompt
    assert "Biodiversity and Habitats" in prompt
    assert "https://example.com/ncert" in prompt
    assert "do not claim" in prompt.casefold()


def test_draft_store_persists_review_state_in_json(tmp_path):
    store = QuestionDraftStore(tmp_path / "drafts.json")
    row = store.add_set(draft_id="draft-1", learner_id="learner-1", context=_context(), questions=[_generated()], generation={"count": 1})
    assert row["status"] == "PENDING_REVIEW"
    updated = store.review_question(draft_id="draft-1", question_id="draft-1-01", decision="APPROVED")
    assert updated["status"] == "APPROVED_FOR_MANUAL_EXPORT"
    payload = json.loads((tmp_path / "drafts.json").read_text())
    assert payload[0]["questions"][0]["editorial_status"] == "APPROVED_FOR_MANUAL_EXPORT"
    assert store.approved_questions("learner-1")[0]["answer"] == "A forest"


def test_draft_store_lists_pending_review_queue(tmp_path):
    store = QuestionDraftStore(tmp_path / "drafts.json")
    store.add_set(draft_id="draft-1", learner_id="learner-1", context=_context(), questions=[_generated()], generation={})
    assert len(store.list_pending_for_review()) == 1
    reviewed = store.review_question(draft_id="draft-1", question_id="draft-1-01", decision="APPROVED")
    assert reviewed["status"] == "APPROVED_FOR_MANUAL_EXPORT"
    assert store.list_pending_for_review() == []


def test_tutor_context_scopes_to_topic_and_keeps_short_history(monkeypatch):
    evs_tutor_service.TUTOR_SESSIONS.clear()
    captured = {}
    def fake_call(prompt, json_schema=None, **kwargs):
        captured["prompt"] = prompt
        return "Habitats provide organisms with resources they need to survive."
    monkeypatch.setattr(evs_tutor_service, "call_gemini", fake_call)
    result = evs_tutor_service.ask_tutor(learner_id="student-1", session_id=None, context=_context(), message="What is a habitat?")
    assert "Biodiversity and Habitats" in captured["prompt"]
    assert result["answer"].startswith("Habitats")
    assert result["message_count"] == 1


def test_tutor_bounds_number_of_in_memory_sessions(monkeypatch):
    evs_tutor_service.TUTOR_SESSIONS.clear()
    monkeypatch.setattr(evs_tutor_service, "MAX_TUTOR_SESSIONS", 2)
    monkeypatch.setattr(evs_tutor_service, "call_gemini", lambda prompt, json_schema=None, **kwargs: "An ecosystem contains living and non-living components.")
    first = evs_tutor_service.ask_tutor(learner_id="student-1", session_id="s1", context=_context(), message="Explain ecosystems")
    evs_tutor_service.ask_tutor(learner_id="student-1", session_id="s2", context=_context(), message="Explain habitats")
    evs_tutor_service.ask_tutor(learner_id="student-1", session_id="s3", context=_context(), message="Explain biodiversity")
    assert len(evs_tutor_service.TUTOR_SESSIONS) == 2
    assert "s1" not in evs_tutor_service.TUTOR_SESSIONS


def test_tutor_rejects_session_from_another_learner(monkeypatch):
    evs_tutor_service.TUTOR_SESSIONS.clear()
    monkeypatch.setattr(evs_tutor_service, "call_gemini", lambda prompt, json_schema=None, **kwargs: "Okay")
    created = evs_tutor_service.ask_tutor(learner_id="student-1", session_id=None, context=_context(), message="Explain habitats")
    with pytest.raises(ValueError, match="does not belong"):
        evs_tutor_service.ask_tutor(learner_id="student-2", session_id=created["session_id"], context=_context(), message="Continue")


def test_youtube_without_gemini_key_returns_template_search(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    result = youtube_service.search_evs_videos(
        "Water conservation", learner_stage="MIDDLE",
        profile_scope={"board_code": "CBSE", "grade_code": "CLASS_6"},
    )
    assert result["gemini_configured"] is False
    assert result["query_source"] == "TEMPLATE_FALLBACK"
    assert "youtube.com/results" in result["search_url"]
    assert "CLASS 6" in result["search_query"]
    assert result["videos"] == []
    assert result["youtube_data_api_required"] is False


def test_gemini_generates_age_appropriate_youtube_search_phrase(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "unit-test-gemini-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.8-flash")
    calls = []

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": "Water conservation explained for CBSE Class 6 students animation India"}]}}]}

    def fake_post(url, *, headers, json, timeout):
        calls.append({"url": url, "headers": headers, "json": json})
        return FakeResponse()

    monkeypatch.setattr(youtube_service, "call_gemini", lambda prompt, **kwargs: (calls.append({"url": "gemini-test", "headers": {"x-goog-api-key": "unit-test-gemini-key"}, "json": {"contents": [{"parts": [{"text": prompt}]}]}}) or "Water conservation explained for CBSE Class 6 students animation India"))
    result = youtube_service.search_evs_videos(
        "Water conservation", learner_stage="MIDDLE",
        profile_scope={"education_system": "SCHOOL", "board_code": "CBSE", "grade_code": "CLASS_6"},
    )

    assert result["query_source"] == "GEMINI"
    assert result["gemini_configured"] is True
    assert result["search_query"].startswith("Water conservation")
    assert "youtube.com/results?search_query=" in result["search_url"]
    assert calls[0]["url"] == "gemini-test"
    assert calls[0]["headers"]["x-goog-api-key"] == "unit-test-gemini-key"
    assert "middle-school learners" in calls[0]["json"]["contents"][0]["parts"][0]["text"]


def test_gemini_invalid_or_failed_response_uses_template_fallback(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "unit-test-gemini-key")

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": "https://youtube.com/watch?v=made-up"}]}}]}

    monkeypatch.setattr(youtube_service, "call_gemini", lambda prompt, **kwargs: "https://youtube.com/watch?v=made-up")
    result = youtube_service.search_evs_videos("Water conservation", learner_stage="MIDDLE")
    assert result["query_source"] == "TEMPLATE_FALLBACK"
    assert "youtube.com/results?search_query=" in result["search_url"]
    assert "Gemini could not create" in result["message"]


def test_learning_plan_suggests_harder_difficulty_after_consistent_high_performance():
    attempts = []
    for index in range(2):
        attempts.append({
            "attempt_id": str(index), "mode": "EVS", "topic": "Biodiversity", "topic_id": "bio",
            "difficulty": "Easy", "learner_stage": "MIDDLE", "accuracy_percent": 100,
            "completed_at": f"2026-12-0{index + 1}T12:00:00Z",
            "question_results": [{"topic_id": "bio", "topic": "Biodiversity", "is_correct": True} for _ in range(3)],
        })
    plan = build_personalized_learning_plan(attempts)
    assert plan["topic_recommendations"][0]["recommended_difficulty"] == "Medium"
    assert plan["questions_answered"] == 6


def test_learning_plan_never_suggests_disallowed_school_difficulty():
    attempts = [{
        "attempt_id": "1", "mode": "EVS", "topic": "Habitats", "topic_id": "habitats",
        "difficulty": "Easy", "learner_stage": "EARLY_FOUNDATION", "accuracy_percent": 100,
        "completed_at": "2026-12-09T10:00:00Z",
        "question_results": [{"topic_id": "habitats", "topic": "Habitats", "is_correct": True} for _ in range(8)],
    }]
    plan = build_personalized_learning_plan(attempts)
    assert plan["topic_recommendations"][0]["recommended_difficulty"] == "Easy"


def test_learning_plan_does_not_count_future_attempts_as_active_days():
    tomorrow = (datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat()
    attempts = [{
        "attempt_id": "future", "mode": "EVS", "topic": "Habitats", "topic_id": "habitats",
        "difficulty": "Easy", "learner_stage": "MIDDLE", "accuracy_percent": 100,
        "completed_at": f"{tomorrow}T10:00:00Z",
        "question_results": [{"topic_id": "habitats", "topic": "Habitats", "is_correct": True}],
    }]
    plan = build_personalized_learning_plan(attempts)
    assert plan["active_days_last_7"] == 0


def test_learning_plan_empty_state():
    plan = build_personalized_learning_plan([])
    assert plan["empty_state"] is True
    assert plan["questions_answered"] == 0
