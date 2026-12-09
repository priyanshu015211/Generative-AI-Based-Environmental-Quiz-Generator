"""Integration tests for the EVS-only FastAPI application."""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import AI_USAGE, AI_IP_USAGE, AI_GLOBAL_USAGE, QUIZ_ATTEMPTS, QUIZ_SESSIONS, app
from src.chatbot.evs_tutor_service import TUTOR_SESSIONS


@pytest.fixture()
def client():
    QUIZ_SESSIONS.clear()
    QUIZ_ATTEMPTS.clear()
    AI_USAGE.clear()
    AI_IP_USAGE.clear()
    AI_GLOBAL_USAGE.clear()
    TUTOR_SESSIONS.clear()
    with TestClient(app) as test_client:
        yield test_client
    QUIZ_SESSIONS.clear()
    QUIZ_ATTEMPTS.clear()
    AI_USAGE.clear()
    AI_IP_USAGE.clear()
    AI_GLOBAL_USAGE.clear()
    TUTOR_SESSIONS.clear()


def _save_school_profile(client, **overrides):
    body = {
        "board_code": "CBSE",
        "grade_code": "CLASS_6",
        "academic_session": "2026-27",
        "medium_of_instruction": "English",
        "student_name": "Test Learner",
    }
    body.update(overrides)
    response = client.post("/api/profile/school", json=body)
    assert response.status_code == 200
    return response.json()["profile"]


def _save_college_profile(client, semester=4, pathway="COMMON"):
    response = client.post("/api/profile", json={"semester": semester, "pathway_code": pathway})
    assert response.status_code == 200
    return response.json()["profile"]


def _school_options(client):
    return client.get("/api/evs/options", params={
        "education_system": "SCHOOL", "board_code": "CBSE", "grade_code": "CLASS_6",
        "academic_session": "2026-27", "medium_of_instruction": "English",
    })


def _college_options(client, semester=4, pathway="COMMON"):
    return client.get("/api/evs/options", params={
        "education_system": "UNIVERSITY", "semester": semester, "pathway_code": pathway,
    })


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["version"] == "1.0.0"


def test_curriculum_endpoint_exposes_only_college_profile_context(client):
    response = client.get("/api/curriculum")
    assert response.status_code == 200
    payload = response.json()
    assert payload["program"]["program_code"] == "VTU-BE-AIML"
    assert [item["semester"] for item in payload["semesters"]] == [3, 4, 5, 6, 7, 8]
    assert "EVS-only" in payload["scope_note"]
    assert all("courses" not in item for item in payload["semesters"])


def test_profile_api_exposes_school_and_college_tracks(client):
    payload = client.get("/api/education/options").json()
    assert {item["code"] for item in payload["education_systems"]} == {"SCHOOL", "UNIVERSITY"}
    assert {item["board_code"] for item in payload["school"]["boards"]} == {"CBSE", "CISCE", "KARNATAKA_STATE"}
    assert payload["college"]["scope_note"].find("general college-level EVS") >= 0
    assert {row["scheme_code"] for row in payload["college"]["available_schemes"]} == {"2022", "2025"}
    assert len(payload["school"]["loaded_evs_catalogues"]) == 5


def test_school_profile_marks_exact_cbse_class6_pilot_as_evs_available(client):
    profile = _save_school_profile(client)
    assert profile["education_system"] == "SCHOOL"
    response = client.post("/api/profile/school", json={
        "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English", "student_name": "Test Learner",
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["coverage"]["status"] == "EVS_AVAILABLE"
    assert payload["coverage"]["question_count"] == 36
    assert payload["profile"]["evs_topic_count"] == 6


def test_school_profile_for_other_board_or_class_is_saved_without_false_content_claim(client):
    response = client.post("/api/profile/school", json={
        "board_code": "CISCE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English",
    })
    assert response.status_code == 200
    assert response.json()["coverage"]["status"] == "EVS_NOT_IMPORTED"
    assert response.json()["coverage"]["question_count"] == 0


def test_school_profile_accepts_karnataka_puc_and_stream(client):
    response = client.post("/api/profile/school", json={
        "board_code": "KARNATAKA_STATE", "grade_code": "PUC_I", "academic_session": "2026-27",
        "medium_of_instruction": "Kannada", "study_stream": "SCIENCE",
    })
    assert response.status_code == 200
    assert response.json()["profile"]["education_system"] == "SCHOOL"
    assert response.json()["coverage"]["status"] == "EVS_NOT_IMPORTED"


def test_school_evs_options_returns_only_cbse_class6_topics(client):
    response = _school_options(client)
    assert response.status_code == 200
    payload = response.json()
    assert payload["available"] is True
    assert payload["question_count"] == 36
    assert len(payload["topics"]) == 6
    assert {topic["topic_id"] for topic in payload["topics"]} == {
        "BIODIVERSITY_HABITATS", "ENDANGERED_SPECIES", "NATURAL_RESOURCES",
        "WATER_CONSERVATION", "FORESTS_AND_SOIL", "WASTE_AND_RECYCLING",
    }
    assert payload["editorial_review_required"] is True


def test_school_evs_options_returns_unavailable_for_unimported_profile(client):
    response = client.get("/api/evs/options", params={
        "education_system": "SCHOOL", "board_code": "CBSE", "grade_code": "CLASS_7",
        "academic_session": "2026-27", "medium_of_instruction": "English",
    })
    assert response.status_code == 200
    assert response.json()["available"] is False
    assert response.json()["topics"] == []
    assert response.json()["question_count"] == 0


def test_college_profile_returns_general_evs_scope_not_course_specific_syllabus(client):
    profile = _save_college_profile(client)
    assert profile["education_system"] == "UNIVERSITY"
    response = _college_options(client)
    assert response.status_code == 200
    payload = response.json()
    assert payload["available"] is True
    assert payload["question_count"] == 105
    assert len(payload["topics"]) == 7
    assert payload["curriculum_alignment"] == "NOT_MAPPED_TO_A_SPECIFIC_UNIVERSITY_OR_SEMESTER"
    assert [row["course_code"] for row in payload["environmental_courses"]] == ["1BEP408"]


def test_college_evs_options_requires_semester_and_pathway(client):
    response = client.get("/api/evs/options", params={"education_system": "UNIVERSITY"})
    assert response.status_code == 422


def test_create_school_evs_quiz_hides_correct_answers_and_explanations(client):
    _save_school_profile(client)
    options = _school_options(client).json()
    topic_id = options["topics"][0]["topic_id"]
    response = client.post("/api/quiz/evs", json={
        "learner_id": "school-learner", "education_system": "SCHOOL", "topic_id": topic_id,
        "difficulty": "Easy", "question_type": "Mixed", "count": 3,
        "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English",
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "EVS"
    assert payload["education_system"] == "SCHOOL"
    assert payload["question_count"] == 3
    assert all("answer" not in question and "explanation" not in question for question in payload["questions"])


def test_school_evs_quiz_rejects_other_class_even_if_board_is_same(client):
    response = client.post("/api/quiz/evs", json={
        "education_system": "SCHOOL", "topic_id": "BIODIVERSITY_HABITATS", "count": 3,
        "question_type": "Mixed", "board_code": "CBSE", "grade_code": "CLASS_7",
        "academic_session": "2026-27", "medium_of_instruction": "English",
    })
    assert response.status_code == 404


def test_school_evs_quiz_rejects_non_mixed_question_format(client):
    response = client.post("/api/quiz/evs", json={
        "education_system": "SCHOOL", "topic_id": "BIODIVERSITY_HABITATS", "count": 3,
        "question_type": "MCQ", "board_code": "CBSE", "grade_code": "CLASS_6",
        "academic_session": "2026-27", "medium_of_instruction": "English",
    })
    assert response.status_code == 422


def test_college_evs_quiz_uses_general_environmental_bank(client):
    _save_college_profile(client)
    options = _college_options(client).json()
    topic = next(item for item in options["topics"] if item["topic_name"] == "Climate Change")
    response = client.post("/api/quiz/evs", json={
        "learner_id": "college-learner", "education_system": "UNIVERSITY", "topic_id": topic["topic_id"],
        "difficulty": "Easy", "question_type": "MCQ", "count": 3,
        "semester": 4, "pathway_code": "COMMON",
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "EVS"
    assert payload["education_system"] == "UNIVERSITY"
    assert payload["content_notice"].find("not mapped") >= 0
    assert all("answer" not in question and "explanation" not in question for question in payload["questions"])


def test_submit_rejects_non_evs_session(client):
    QUIZ_SESSIONS["legacy-session"] = {"mode": "CURRICULUM", "result": None, "questions": []}
    response = client.post("/api/quiz/legacy-session/submit", json={"answers": {}})
    assert response.status_code == 410


def test_evs_quiz_submission_records_topic_concept_and_score(client):
    _save_school_profile(client)
    topic_id = _school_options(client).json()["topics"][0]["topic_id"]
    created = client.post("/api/quiz/evs", json={
        "learner_id": "school-learner", "education_system": "SCHOOL", "topic_id": topic_id,
        "difficulty": "Easy", "question_type": "Mixed", "count": 3,
        "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English",
    }).json()
    stored = QUIZ_SESSIONS[created["quiz_id"]]["questions"]
    answers = {item["question_id"]: item["answer"] for item in stored}
    submitted = client.post(f"/api/quiz/{created['quiz_id']}/submit", json={"answers": answers})
    assert submitted.status_code == 200
    result = submitted.json()
    assert result["score"] == 3
    assert result["mode"] == "EVS"
    assert all(item["topic_id"] == topic_id for item in result["results"])
    assert all(item["concept_id"] for item in result["results"])
    assert len(QUIZ_ATTEMPTS) == 1


def test_evs_performance_summary_aggregates_topic_and_concept(client):
    _save_school_profile(client)
    topic_id = _school_options(client).json()["topics"][0]["topic_id"]
    created = client.post("/api/quiz/evs", json={
        "learner_id": "learner-evs", "education_system": "SCHOOL", "topic_id": topic_id,
        "difficulty": "Easy", "question_type": "Mixed", "count": 3,
        "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English",
    }).json()
    stored = QUIZ_SESSIONS[created["quiz_id"]]["questions"]
    client.post(f"/api/quiz/{created['quiz_id']}/submit", json={"answers": {item["question_id"]: item["answer"] for item in stored}})
    summary = client.get("/api/analytics/summary", params={"learner_id": "learner-evs"}).json()
    assert summary["evs"]["attempt_count"] == 1
    assert summary["evs"]["questions_answered"] == 3
    assert summary["evs"]["topics"][0]["topic_id"] == topic_id
    assert summary["evs"]["concepts"]


def test_analytics_are_isolated_by_signed_browser_cookie_not_client_supplied_identifier(client):
    _save_college_profile(client)
    options = _college_options(client).json()
    topic_id = options["topics"][0]["topic_id"]
    created = client.post("/api/quiz/evs", json={
        "learner_id": "attacker-chosen-id", "education_system": "UNIVERSITY", "topic_id": topic_id,
        "difficulty": "Easy", "question_type": "MCQ", "count": 3,
        "semester": 4, "pathway_code": "COMMON",
    }).json()
    stored = QUIZ_SESSIONS[created["quiz_id"]]["questions"]
    client.post(f"/api/quiz/{created['quiz_id']}/submit", json={"answers": {item["question_id"]: item["answer"] for item in stored}})

    own = client.get("/api/analytics/summary", params={"learner_id": "someone-elses-id"}).json()
    assert own["evs"]["questions_answered"] == 3

    from fastapi.testclient import TestClient
    with TestClient(app) as other_browser:
        other = other_browser.get("/api/analytics/summary", params={"learner_id": "attacker-chosen-id"}).json()
    assert other["evs"]["questions_answered"] == 0


def test_signed_session_cookie_is_httponly_and_tampering_rotates_identity(client):
    first = client.get("/api/analytics/summary")
    assert first.status_code == 200
    cookie_header = first.headers.get("set-cookie", "").lower()
    assert "httponly" in cookie_header
    assert "samesite=lax" in cookie_header
    assert "ecoquiz_session=" in cookie_header
    original = client.cookies.get("ecoquiz_session")
    assert original

    tampered = original[:-1] + ("0" if original[-1] != "0" else "1")
    client.cookies.clear()
    client.cookies.set("ecoquiz_session", tampered, domain="testserver.local", path="/")
    response = client.get("/api/analytics/summary")
    assert response.status_code == 200
    rotated = response.headers.get("set-cookie", "")
    assert "ecoquiz_session=" in rotated
    assert tampered not in rotated


@pytest.mark.parametrize("path,method,body", [
    ("/api/quiz/options", "get", None),
    ("/api/question-bank/options", "get", None),
    ("/api/curriculum/semesters/4/courses?pathway_code=COMMON", "get", None),
    ("/api/curriculum/semesters/4/courses/1BAI403/syllabus?pathway_code=COMMON", "get", None),
    ("/api/quiz", "post", {"topic": "Biodiversity", "difficulty": "Easy", "question_type": "MCQ", "count": 3}),
    ("/api/quiz/curriculum", "post", {"course_code": "1BAI403", "difficulty": "Easy", "count": 3}),
])
def test_non_evs_endpoints_are_retired(client, path, method, body):
    response = getattr(client, method)(path, json=body) if method == "post" else getattr(client, method)(path)
    assert response.status_code == 410


def test_evs_quiz_rejects_invalid_learner_identifier(client):
    response = client.post("/api/quiz/evs", json={
        "learner_id": "bad id", "education_system": "SCHOOL", "topic_id": "BIODIVERSITY_HABITATS",
        "difficulty": "Easy", "question_type": "Mixed", "count": 3,
        "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English",
    })
    assert response.status_code == 422


def test_cbse_and_cisce_secondary_evs_catalogues_are_loaded_and_source_linked(client):
    for board, grade, expected_count in [
        ("CBSE", "CLASS_9", 15), ("CBSE", "CLASS_10", 12),
        ("CISCE", "CLASS_9", 24), ("CISCE", "CLASS_10", 21),
    ]:
        response = client.get("/api/evs/options", params={
            "education_system": "SCHOOL", "board_code": board, "grade_code": grade,
            "academic_session": "2026-27", "medium_of_instruction": "English",
        })
        assert response.status_code == 200
        payload = response.json()
        assert payload["available"] is True
        assert payload["question_count"] == expected_count
        assert payload["learner_stage"] == "SECONDARY"
        assert payload["difficulties"] == ["Medium", "Hard"]
        assert payload["quality_report"]["automated_issue_count"] == 0
        assert payload["quality_report"]["human_review_status"] == "PENDING"


def test_secondary_school_quiz_uses_only_stage_appropriate_difficulty(client):
    topic_id = "ORGANISMS_ECOSYSTEMS"
    response = client.post("/api/quiz/evs", json={
        "learner_id": "cbse9-learner", "education_system": "SCHOOL", "topic_id": topic_id,
        "difficulty": "Medium", "question_type": "Mixed", "count": 3,
        "board_code": "CBSE", "grade_code": "CLASS_9", "academic_session": "2026-27",
        "medium_of_instruction": "English",
    })
    assert response.status_code == 200
    assert all(question["difficulty"] in {"Medium", "Hard"} for question in response.json()["questions"])


def test_college_2022_profile_exposes_only_bcs508_semester_five_mapping(client):
    profile = client.post("/api/profile", json={"scheme_code": "2022", "semester": 5, "pathway_code": "COMMON"})
    assert profile.status_code == 200
    assert profile.json()["profile"]["scheme_code"] == "2022"
    assert profile.json()["coverage"]["course_code"] == "BCS508"
    options = client.get("/api/evs/options", params={
        "education_system": "UNIVERSITY", "scheme_code": "2022", "semester": 5, "pathway_code": "COMMON",
    })
    assert options.status_code == 200
    payload = options.json()
    assert payload["available"] is True
    assert payload["course"]["course_code"] == "BCS508"
    assert payload["question_count"] == 77
    assert [row["module_number"] for row in payload["topics"]] == [1, 2, 3, 4, 5]


def test_vtu_2022_bcs508_module_quiz_is_created_and_answers_are_hidden(client):
    options = client.get("/api/evs/options", params={
        "education_system": "UNIVERSITY", "scheme_code": "2022", "semester": 5, "pathway_code": "COMMON",
    }).json()
    module = options["topics"][-1]
    response = client.post("/api/quiz/evs", json={
        "learner_id": "vtu-2022-student", "education_system": "UNIVERSITY", "scheme_code": "2022",
        "semester": 5, "pathway_code": "COMMON", "topic_id": module["topic_id"],
        "difficulty": "Medium", "question_type": "MCQ", "count": 3,
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["course_code"] == "BCS508"
    assert payload["scheme_code"] == "2022"
    assert payload["question_count"] == 3
    assert all("answer" not in q and "explanation" not in q for q in payload["questions"])


def test_2022_bcs508_mapping_is_not_reused_for_2025_scheme(client):
    profile = client.post("/api/profile", json={"scheme_code": "2025", "semester": 5, "pathway_code": "COMMON"})
    assert profile.status_code == 200
    options = client.get("/api/evs/options", params={
        "education_system": "UNIVERSITY", "scheme_code": "2025", "semester": 5, "pathway_code": "COMMON",
    }).json()
    assert options["bank_type"] != "UNIVERSITY_SYLLABUS_ALIGNED_EVS_PRACTICE"
    assert options["question_count"] == 105


def test_vtu_2022_course_profile_rejects_unimported_semester(client):
    response = client.post("/api/profile", json={"scheme_code": "2022", "semester": 4, "pathway_code": "COMMON"})
    assert response.status_code == 422


def test_middle_school_api_rejects_hard_difficulty(client):
    response = client.post("/api/quiz/evs", json={
        "learner_id": "cbse6-hard-test", "education_system": "SCHOOL",
        "topic_id": "BIODIVERSITY_HABITATS", "difficulty": "Hard",
        "question_type": "Mixed", "count": 3, "board_code": "CBSE",
        "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English",
    })
    assert response.status_code == 422
    assert "Middle school" in response.json()["detail"]


def test_ai_status_reports_missing_provider_keys(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("EDUCATOR_REVIEW_TOKEN", raising=False)
    response = client.get("/api/ai/status")
    assert response.status_code == 200
    assert response.json()["question_generation_configured"] is False
    assert response.json()["tutor_configured"] is False
    assert response.json()["gemini_video_query_configured"] is False
    assert response.json()["gemini_video_query_model"] is None
    assert response.json()["youtube_data_api_required"] is False
    assert response.json()["video_search_mode"] == "GEMINI_QUERY_TO_YOUTUBE_SEARCH"
    assert response.json()["educator_review_configured"] is False


def test_ai_status_uses_gemini_for_generator_tutor_and_youtube(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "unit-test-gemini-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.8-flash")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    response = client.get("/api/ai/status")
    assert response.status_code == 200
    payload = response.json()
    assert payload["question_generation_configured"] is True
    assert payload["tutor_configured"] is True
    assert payload["provider"] == "Google Gemini API"
    assert payload["model"] == "gemini-3.8-flash"
    assert payload["gemini_video_query_configured"] is True
    assert payload["gemini_video_query_model"] == "gemini-3.8-flash"


def test_educator_review_is_disabled_until_server_token_is_configured(client, monkeypatch):
    monkeypatch.delenv("EDUCATOR_REVIEW_TOKEN", raising=False)
    response = client.get("/api/ai/question-drafts/review-queue")
    assert response.status_code == 503


def test_ai_generation_explains_missing_api_key(client, monkeypatch):
    monkeypatch.setattr("backend.app.main.ai_is_configured", lambda: False)
    response = client.post("/api/ai/questions/generate", json={
        "learner_id": "school-learner", "education_system": "SCHOOL", "topic_id": "BIODIVERSITY_HABITATS",
        "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English", "difficulty": "Easy", "question_type": "Mixed", "count": 3,
    })
    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]


def test_ai_generation_creates_separate_reviewable_draft_without_activating_bank(client, monkeypatch, tmp_path):
    from backend.app import main
    monkeypatch.setattr(main, "ai_is_configured", lambda: True)
    monkeypatch.setattr(main, "AI_DRAFT_STORE", __import__("src.ai_generation.draft_store", fromlist=["QuestionDraftStore"]).QuestionDraftStore(tmp_path / "drafts.json"))
    generated = [{
        "question": f"Which place provides habitat resources for animals number {index}?",
        "type": "MCQ", "difficulty": "Easy",
        "options": ["A forest", "A parking lot", "A shopping mall", "A concrete wall"],
        "answer": "A forest", "explanation": "Forests provide food, water and shelter to many organisms.",
        "concept": "Habitats", "cognitive_level": "UNDERSTANDING",
    } for index in range(3)]
    monkeypatch.setattr(main, "generate_questions", lambda *args, **kwargs: generated)
    response = client.post("/api/ai/questions/generate", json={
        "learner_id": "school-learner", "education_system": "SCHOOL", "topic_id": "BIODIVERSITY_HABITATS",
        "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English", "difficulty": "Easy", "question_type": "Mixed", "count": 3,
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["draft"]["status"] == "PENDING_REVIEW"
    assert len(payload["draft"]["questions"]) == 3
    assert payload["draft"]["questions"][0]["editorial_status"] == "AI_DRAFT_REVIEW_REQUIRED"
    assert payload["review_notice"].find("not been added") >= 0
    listed = client.get("/api/ai/question-drafts").json()
    assert len(listed["drafts"]) == 1
    question_id = payload["draft"]["questions"][0]["question_id"]
    draft_id = payload["draft"]["draft_id"]
    monkeypatch.setenv("EDUCATOR_REVIEW_TOKEN", "test-educator-secret")
    unauthorized_queue = client.get("/api/ai/question-drafts/review-queue")
    assert unauthorized_queue.status_code == 403
    queue = client.get("/api/ai/question-drafts/review-queue", headers={"X-Educator-Token": "test-educator-secret"})
    assert queue.status_code == 200
    assert len(queue.json()["drafts"]) == 1
    forbidden_review = client.post(f"/api/ai/question-drafts/{draft_id}/{question_id}/review", json={
        "decision": "APPROVED", "reviewer_note": "Checked against topic source.",
    })
    assert forbidden_review.status_code == 403
    reviewed = client.post(f"/api/ai/question-drafts/{draft_id}/{question_id}/review", headers={"X-Educator-Token": "test-educator-secret"}, json={
        "decision": "APPROVED", "reviewer_note": "Checked against topic source.",
    })
    assert reviewed.status_code == 200
    assert reviewed.json()["active_bank_updated"] is False
    assert reviewed.json()["draft"]["questions"][0]["reviewed_by"] == "EDUCATOR_TOKEN"


def test_tutor_requires_api_key(client, monkeypatch):
    monkeypatch.setattr("backend.app.main.ai_is_configured", lambda: False)
    response = client.post("/api/ai/tutor/chat", json={
        "learner_id": "school-learner", "education_system": "SCHOOL", "topic_id": "BIODIVERSITY_HABITATS",
        "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English", "message": "What is biodiversity?",
    })
    assert response.status_code == 503


def test_youtube_endpoint_returns_template_search_without_gemini_key(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    response = client.post("/api/videos/recommendations", json={
        "learner_id": "school-learner", "education_system": "SCHOOL", "topic_id": "BIODIVERSITY_HABITATS",
        "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English",
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["query_source"] == "TEMPLATE_FALLBACK"
    assert payload["youtube_data_api_required"] is False
    assert "youtube.com/results" in payload["search_url"]
    assert "CLASS 6" in payload["search_query"]
    assert payload["videos"] == []


def test_youtube_recommendations_are_rate_limited_per_signed_session(client, monkeypatch):
    from backend.app import main
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(main, "search_evs_videos", lambda *args, **kwargs: {
        "query_source": "TEMPLATE_FALLBACK", "search_query": "Water conservation educational video",
        "search_url": "https://www.youtube.com/results?search_query=water", "videos": [],
        "youtube_data_api_required": False,
    })
    payload = {
        "learner_id": "video-learner", "education_system": "SCHOOL", "topic_id": "BIODIVERSITY_HABITATS",
        "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English",
    }
    for _ in range(8):
        assert client.post("/api/videos/recommendations", json=payload).status_code == 200
    response = client.post("/api/videos/recommendations", json=payload)
    assert response.status_code == 429


def test_video_search_obeys_global_daily_budget(client, monkeypatch):
    from backend.app import main
    monkeypatch.setattr(main, "VIDEO_QUERY_GLOBAL_DAILY_LIMIT", 2)
    monkeypatch.setattr(main, "search_evs_videos", lambda *args, **kwargs: {
        "query_source": "TEMPLATE_FALLBACK", "search_query": "Water conservation educational video",
        "search_url": "https://www.youtube.com/results?search_query=water", "videos": [],
        "youtube_data_api_required": False,
    })
    payload = {
        "learner_id": "first-student", "education_system": "SCHOOL", "topic_id": "BIODIVERSITY_HABITATS",
        "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English",
    }
    assert client.post("/api/videos/recommendations", json=payload).status_code == 200
    assert client.post("/api/videos/recommendations", json=payload).status_code == 200
    response = client.post("/api/videos/recommendations", json=payload).status_code
    assert response == 429


def test_learning_plan_endpoint_returns_empty_plan_for_new_learner(client):
    response = client.get("/api/learning/plan", params={"learner_id": "new-learner"})
    assert response.status_code == 200
    assert response.json()["empty_state"] is True


def test_quiz_submission_is_bound_to_the_browser_session(client):
    _save_school_profile(client)
    topic_id = _school_options(client).json()["topics"][0]["topic_id"]
    created = client.post("/api/quiz/evs", json={
        "learner_id": "chosen-by-client", "education_system": "SCHOOL", "topic_id": topic_id,
        "difficulty": "Easy", "question_type": "Mixed", "count": 3,
        "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English",
    }).json()
    stored = QUIZ_SESSIONS[created["quiz_id"]]["questions"]
    answers = {item["question_id"]: item["answer"] for item in stored}

    from fastapi.testclient import TestClient
    with TestClient(app) as different_browser:
        denied = different_browser.post(f"/api/quiz/{created['quiz_id']}/submit", json={"answers": answers})
    assert denied.status_code == 404
    accepted = client.post(f"/api/quiz/{created['quiz_id']}/submit", json={"answers": answers})
    assert accepted.status_code == 200


def test_ai_generation_ip_limit_cannot_be_bypassed_by_new_browser_cookie(client, monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from backend.app import main
    from src.ai_generation.draft_store import QuestionDraftStore

    monkeypatch.setattr(main, "ai_is_configured", lambda: True)
    monkeypatch.setattr(main, "AI_DRAFT_STORE", QuestionDraftStore(tmp_path / "ip-limited-drafts.json"))
    monkeypatch.setattr(main, "AI_GENERATION_IP_DAILY_LIMIT", 1)
    generated = [{
        "question": f"Which environment provides habitat resources {index}?",
        "type": "MCQ", "difficulty": "Easy",
        "options": ["A forest", "A parking lot", "A shopping mall", "A concrete wall"],
        "answer": "A forest", "explanation": "Forests provide food, water and shelter.",
        "concept": "Habitats", "cognitive_level": "UNDERSTANDING",
    } for index in range(3)]
    monkeypatch.setattr(main, "generate_questions", lambda *args, **kwargs: generated)
    payload = {
        "learner_id": "client-selected-first-id", "education_system": "SCHOOL", "topic_id": "BIODIVERSITY_HABITATS",
        "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
        "medium_of_instruction": "English", "difficulty": "Easy", "question_type": "Mixed", "count": 3,
    }
    first = client.post("/api/ai/questions/generate", json=payload)
    assert first.status_code == 200

    with TestClient(app) as second_browser:
        second = second_browser.post(
            "/api/ai/questions/generate",
            headers={"X-Forwarded-For": "203.0.113.100"},
            json={**payload, "learner_id": "different-client-id"},
        )
    assert second.status_code == 429
    assert "network" in second.json()["detail"].lower()


def test_question_drafts_cannot_be_read_by_guessing_another_learner_id(client, monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from backend.app import main
    from src.ai_generation.draft_store import QuestionDraftStore

    monkeypatch.setattr(main, "AI_DRAFT_STORE", QuestionDraftStore(tmp_path / "draft-isolation.json"))
    main.AI_DRAFT_STORE.add_set(
        draft_id="isolated-draft", learner_id="signed-cookie-owner",
        context={"profile_scope": {}, "topic": {}, "sources": []},
        questions=[], generation={},
    )
    # The current browser has a different signed identity; the query string is ignored.
    response = client.get("/api/ai/question-drafts", params={"learner_id": "signed-cookie-owner"})
    assert response.status_code == 200
    assert response.json()["drafts"] == []

    with TestClient(app) as owner_browser:
        owner_browser.cookies.set("ecoquiz_session", "invalid-client-forged-session")
        other = owner_browser.get("/api/ai/question-drafts").json()
    assert other["drafts"] == []


def test_untrusted_browser_origin_cannot_mutate_api(client):
    response = client.post(
        "/api/profile/school",
        headers={"Origin": "https://untrusted.example"},
        json={
            "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
            "medium_of_instruction": "English",
        },
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "This browser origin is not allowed."


def test_production_mutations_require_origin_header(client, monkeypatch):
    from backend.app import main as app_module
    monkeypatch.setattr(app_module, "APP_ENV", "production")
    response = client.post("/api/auth/logout", json={})
    assert response.status_code == 403
    assert "trusted browser origin" in response.json()["detail"].lower()


def test_signed_session_tokens_expire_and_reject_future_timestamps():
    from datetime import datetime, timedelta, timezone
    from backend.app import main

    now = datetime.now(timezone.utc)
    expired_issued_at = str(int((now - timedelta(seconds=main.SESSION_COOKIE_MAX_AGE + 1)).timestamp()))
    session_id = "a" * 32
    expired_token = f"{session_id}.{expired_issued_at}.{main._session_signature(session_id, expired_issued_at)}"
    assert main._read_signed_session(expired_token) is None

    future_issued_at = str(int((now + timedelta(minutes=5)).timestamp()))
    future_token = f"{session_id}.{future_issued_at}.{main._session_signature(session_id, future_issued_at)}"
    assert main._read_signed_session(future_token) is None


def test_learner_scoped_api_responses_are_not_cacheable(client):
    response = client.get("/api/analytics/summary")
    assert response.status_code == 200
    assert response.headers.get("cache-control") == "no-store"
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"


def test_forwarded_ip_header_is_not_trusted_for_rate_limit_identity(client, monkeypatch):
    from backend.app import main

    first_request_ip = main._request_ip
    # The IP identity is derived from the ASGI peer address, not a caller-provided header.
    request = type("RequestStub", (), {"client": type("Client", (), {"host": "203.0.113.10"})()})()
    assert first_request_ip(request) == "203.0.113.10"


def test_educator_review_queue_is_not_cacheable(client, monkeypatch):
    monkeypatch.setenv("EDUCATOR_REVIEW_TOKEN", "test-educator-secret")
    response = client.get("/api/ai/question-drafts/review-queue", headers={"X-Educator-Token": "test-educator-secret"})
    assert response.status_code == 200
    assert response.headers.get("cache-control") == "no-store"
