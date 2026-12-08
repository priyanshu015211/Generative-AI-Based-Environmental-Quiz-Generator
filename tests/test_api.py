"""Integration tests for the FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import QUIZ_SESSIONS, app


@pytest.fixture()
def client():
    QUIZ_SESSIONS.clear()
    with TestClient(app) as test_client:
        yield test_client
    QUIZ_SESSIONS.clear()


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_curriculum_endpoint_returns_only_loaded_semesters(client):
    response = client.get("/api/curriculum")
    assert response.status_code == 200
    payload = response.json()
    assert payload["program"]["program_code"] == "VTU-BE-AIML"
    assert [item["semester"] for item in payload["semesters"]] == [3, 4, 5, 6, 7, 8]


def test_course_endpoint_returns_common_semester_courses(client):
    response = client.get("/api/curriculum/semesters/4/courses?pathway_code=COMMON")
    assert response.status_code == 200
    payload = response.json()
    assert payload["semester"] == 4
    assert payload["course_count"] > 0


def test_course_endpoint_rejects_unavailable_pathway(client):
    response = client.get("/api/curriculum/semesters/4/courses?pathway_code=A")
    assert response.status_code == 422


def test_course_endpoint_rejects_semester_outside_catalogue(client):
    response = client.get("/api/curriculum/semesters/2/courses?pathway_code=COMMON")
    assert response.status_code == 404


def test_profile_endpoint_builds_common_semester_profile(client):
    response = client.post(
        "/api/profile",
        json={"semester": 4, "student_name": " Student ", "institution_name": " College "},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["profile"]["student_name"] == "Student"
    assert payload["profile"]["institution_name"] == "College"
    assert payload["profile"]["pathway_code"] == "COMMON"
    assert len(payload["courses"]) == payload["profile"]["course_count"]


def test_profile_endpoint_requires_scheme_for_final_year(client):
    response = client.post("/api/profile", json={"semester": 7})
    assert response.status_code == 422
    assert any("Choose Scheme A or Scheme B" in item for item in response.json()["detail"])


def test_profile_endpoint_accepts_final_year_pathway(client):
    response = client.post("/api/profile", json={"semester": 8, "pathway_code": "B"})
    assert response.status_code == 200
    assert response.json()["profile"]["pathway_code"] == "B"


def test_quiz_options_endpoint_describes_available_practice_bank(client):
    response = client.get("/api/quiz/options")
    assert response.status_code == 200
    payload = response.json()
    assert "Climate Change" in payload["topics"]
    assert payload["question_counts"] == [3, 4, 5]
    assert "not yet mapped" in payload["content_note"]


def test_create_quiz_does_not_expose_answers(client):
    response = client.post(
        "/api/quiz",
        json={"topic": "Climate Change", "difficulty": "Easy", "question_type": "MCQ", "count": 3},
    )
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["questions"]) == 3
    assert all("answer" not in question for question in payload["questions"])
    assert all("explanation" not in question for question in payload["questions"])


def test_quiz_submission_returns_review_and_score(client):
    created = client.post(
        "/api/quiz",
        json={"topic": "Climate Change", "difficulty": "Easy", "question_type": "MCQ", "count": 3},
    ).json()
    quiz_id = created["quiz_id"]
    response = client.post(f"/api/quiz/{quiz_id}/submit", json={"answers": {}})
    assert response.status_code == 200
    payload = response.json()
    assert payload["score"] == 0
    assert payload["total"] == 3
    assert len(payload["results"]) == 3
    assert all(item["selected_answer"] is None for item in payload["results"])
    assert all(item["correct_answer"] for item in payload["results"])
    assert all(item["explanation"] for item in payload["results"])



def test_quiz_submission_scores_correct_answers(client):
    created = client.post(
        "/api/quiz",
        json={"topic": "Climate Change", "difficulty": "Easy", "question_type": "MCQ", "count": 3},
    ).json()
    stored_questions = QUIZ_SESSIONS[created["quiz_id"]]["questions"]
    answers = {
        question["question_id"]: question["answer"]
        for question in stored_questions
    }
    response = client.post(
        f"/api/quiz/{created['quiz_id']}/submit",
        json={"answers": answers},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["score"] == 3
    assert payload["accuracy"] == 1.0
    assert all(item["is_correct"] for item in payload["results"])


def test_quiz_submission_rejects_unknown_question_id(client):
    created = client.post(
        "/api/quiz",
        json={"topic": "Climate Change", "difficulty": "Easy", "question_type": "MCQ", "count": 3},
    ).json()
    response = client.post(
        f"/api/quiz/{created['quiz_id']}/submit",
        json={"answers": {"not-a-question": "A"}},
    )
    assert response.status_code == 422

def test_quiz_submission_cannot_be_repeated(client):
    created = client.post(
        "/api/quiz",
        json={"topic": "Climate Change", "difficulty": "Easy", "question_type": "MCQ", "count": 3},
    ).json()
    first = client.post(f"/api/quiz/{created['quiz_id']}/submit", json={"answers": {}})
    second = client.post(f"/api/quiz/{created['quiz_id']}/submit", json={"answers": {}})
    assert first.status_code == 200
    assert second.status_code == 409


def test_create_quiz_rejects_unknown_topic(client):
    response = client.post(
        "/api/quiz",
        json={"topic": "Made-up topic", "difficulty": "Easy", "question_type": "MCQ", "count": 3},
    )
    assert response.status_code == 422


def test_create_quiz_rejects_unsupported_count(client):
    response = client.post(
        "/api/quiz",
        json={"topic": "Climate Change", "difficulty": "Easy", "question_type": "MCQ", "count": 2},
    )
    assert response.status_code == 422


def test_quiz_unknown_id_returns_not_found(client):
    response = client.post("/api/quiz/not-a-real-quiz/submit", json={"answers": {}})
    assert response.status_code == 404


def test_curriculum_endpoint_reports_detailed_syllabus_coverage(client):
    response = client.get("/api/curriculum")

    assert response.status_code == 200
    coverage = response.json()["detailed_syllabus_coverage"]
    assert coverage["available_semesters"] == [4]
    assert set(coverage["available_course_codes"]) == {
        "1BAI402",
        "1BAI403",
        "1BAI404",
        "1BCS407",
    }
    assert set(coverage["withheld_course_codes"]) == {"1BAI401", "1BAIL405"}


def test_course_endpoint_includes_detailed_syllabus_statuses(client):
    response = client.get("/api/curriculum/semesters/4/courses?pathway_code=COMMON")

    assert response.status_code == 200
    by_code = {course.get("course_code"): course for course in response.json()["courses"]}
    assert by_code["1BAI402"]["syllabus_status"] == "AVAILABLE"
    assert by_code["1BAI402"]["syllabus_module_count"] == 5
    assert by_code["1BAI401"]["syllabus_status"] == "PENDING_REVIEW"
    assert by_code["1BAIL405"]["syllabus_status"] == "PENDING_REVIEW"


@pytest.mark.parametrize("course_code", ["1BAI402", "1BAI403", "1BAI404", "1BCS407"])
def test_verified_course_syllabus_endpoint_returns_modules_and_source(client, course_code):
    response = client.get(
        f"/api/curriculum/semesters/4/courses/{course_code}/syllabus?pathway_code=COMMON"
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["syllabus"]["course_code"] == course_code
    assert len(payload["syllabus"]["modules"]) == 5
    assert payload["source"]["source_url"].endswith("4aimlsyll.pdf")


def test_syllabus_endpoint_withholds_course_with_semester_mismatch(client):
    response = client.get(
        "/api/curriculum/semesters/4/courses/1BAI401/syllabus?pathway_code=COMMON"
    )

    assert response.status_code == 409
    assert "Semester 3" in response.json()["detail"]


def test_syllabus_endpoint_returns_not_found_for_course_not_in_semester(client):
    response = client.get(
        "/api/curriculum/semesters/4/courses/1BCS302/syllabus?pathway_code=COMMON"
    )

    assert response.status_code == 404
    assert "not part" in response.json()["detail"]


def test_syllabus_endpoint_does_not_offer_unimported_semester_three_details(client):
    response = client.get(
        "/api/curriculum/semesters/3/courses/1BCS302/syllabus?pathway_code=COMMON"
    )

    assert response.status_code == 404
    assert "not been imported" in response.json()["detail"]
