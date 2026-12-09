"""Integration tests for the FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import QUIZ_ATTEMPTS, QUIZ_SESSIONS, app


@pytest.fixture()
def client():
    QUIZ_SESSIONS.clear()
    QUIZ_ATTEMPTS.clear()
    with TestClient(app) as test_client:
        yield test_client
    QUIZ_SESSIONS.clear()
    QUIZ_ATTEMPTS.clear()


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


def test_curriculum_question_bank_options_endpoint_reports_verified_coverage(client):
    response = client.get("/api/question-bank/options")

    assert response.status_code == 200
    payload = response.json()
    assert payload["question_count"] == 60
    assert payload["course_count"] == 4
    assert payload["semester"] == 4
    assert payload["editorial_review_required"] is True
    assert {course["course_code"] for course in payload["courses"]} == {
        "1BAI402", "1BAI403", "1BAI404", "1BCS407"
    }


def test_create_curriculum_quiz_hides_answers_and_explanations(client):
    response = client.post(
        "/api/quiz/curriculum",
        json={"course_code": "1BAI403", "difficulty": "Medium", "count": 5},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "CURRICULUM"
    assert payload["course_code"] == "1BAI403"
    assert payload["semester"] == 4
    assert payload["question_count"] == 5
    assert all("answer" not in item and "explanation" not in item for item in payload["questions"])
    assert all(item["course_code"] == "1BAI403" for item in payload["questions"])


def test_create_module_quiz_returns_only_selected_module(client):
    response = client.post(
        "/api/quiz/curriculum",
        json={"course_code": "1BAI404", "module_number": 2, "difficulty": "Easy", "count": 3},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["module_number"] == 2
    assert payload["question_count"] == 3
    assert all(item["module_number"] == 2 for item in payload["questions"])
    assert len({item["type"] for item in payload["questions"]}) == 3


def test_create_curriculum_quiz_rejects_course_without_question_bank_coverage(client):
    response = client.post(
        "/api/quiz/curriculum",
        json={"course_code": "1BAI401", "difficulty": "Easy", "count": 3},
    )

    assert response.status_code == 404


def test_create_curriculum_quiz_rejects_unknown_module(client):
    response = client.post(
        "/api/quiz/curriculum",
        json={"course_code": "1BAI402", "module_number": 12, "difficulty": "Easy", "count": 3},
    )

    assert response.status_code == 404


def test_module_quiz_rejects_count_above_available_module_questions(client):
    response = client.post(
        "/api/quiz/curriculum",
        json={"course_code": "1BAI402", "module_number": 1, "difficulty": "Easy", "count": 4},
    )

    assert response.status_code == 422


def test_curriculum_quiz_submission_returns_mapping_metadata_for_review(client):
    created = client.post(
        "/api/quiz/curriculum",
        json={"course_code": "1BCS407", "module_number": 5, "difficulty": "Hard", "count": 3},
    ).json()
    stored = QUIZ_SESSIONS[created["quiz_id"]]["questions"]
    answers = {question["question_id"]: question["answer"] for question in stored}

    response = client.post(
        f"/api/quiz/{created['quiz_id']}/submit",
        json={"answers": answers},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "CURRICULUM"
    assert payload["course_code"] == "1BCS407"
    assert payload["module_number"] == 5
    assert payload["score"] == 3
    assert all(item["concept"] for item in payload["results"])
    assert all(item["module_number"] == 5 for item in payload["results"])


# Phase 6: in-memory analytics and concept-level performance.

def _complete_module_quiz(client, learner_id, answers_correctly):
    created = client.post(
        "/api/quiz/curriculum",
        json={
            "learner_id": learner_id,
            "course_code": "1BAI402",
            "module_number": 1,
            "difficulty": "Easy",
            "count": 3,
        },
    )
    assert created.status_code == 200
    assert "learner_id" not in created.json()
    quiz_id = created.json()["quiz_id"]
    stored_questions = QUIZ_SESSIONS[quiz_id]["questions"]
    answers = (
        {question["question_id"]: question["answer"] for question in stored_questions}
        if answers_correctly
        else {}
    )
    submitted = client.post(f"/api/quiz/{quiz_id}/submit", json={"answers": answers})
    assert submitted.status_code == 200
    assert submitted.json()["attempt_recorded"] is True
    return submitted.json()


def test_analytics_summary_starts_empty_for_browser_learner(client):
    response = client.get("/api/analytics/summary?learner_id=learner-alpha")

    assert response.status_code == 200
    payload = response.json()
    assert payload["storage_mode"] == "IN_MEMORY"
    assert payload["overall"]["attempt_count"] == 0
    assert payload["overall"]["questions_answered"] == 0
    assert payload["overall"]["accuracy_percent"] == 0
    assert payload["curriculum"]["courses"] == []


def test_curriculum_analytics_aggregates_course_module_and_concepts(client):
    _complete_module_quiz(client, "learner-alpha", answers_correctly=False)
    _complete_module_quiz(client, "learner-alpha", answers_correctly=True)

    response = client.get("/api/analytics/summary?learner_id=learner-alpha")
    assert response.status_code == 200
    payload = response.json()

    assert payload["overall"]["attempt_count"] == 2
    assert payload["overall"]["questions_answered"] == 6
    assert payload["overall"]["correct_answers"] == 3
    assert payload["overall"]["accuracy_percent"] == 50.0
    assert payload["curriculum"]["attempt_count"] == 2
    assert len(payload["curriculum"]["courses"]) == 1

    course = payload["curriculum"]["courses"][0]
    assert course["course_code"] == "1BAI402"
    assert course["questions_answered"] == 6
    assert course["accuracy_percent"] == 50.0
    assert len(course["modules"]) == 1

    module = course["modules"][0]
    assert module["module_number"] == 1
    assert module["questions_answered"] == 6
    assert len(module["concepts"]) == 3
    assert all(item["status"] == "NEEDS_REVIEW" for item in module["concepts"])
    assert len(payload["curriculum"]["weak_concepts"]) == 3
    assert len(payload["recent_attempts"]) == 2


def test_concept_classification_waits_for_minimum_evidence(client):
    _complete_module_quiz(client, "learner-beta", answers_correctly=False)

    response = client.get("/api/analytics/summary?learner_id=learner-beta")
    payload = response.json()
    concepts = payload["curriculum"]["courses"][0]["modules"][0]["concepts"]

    assert all(item["status"] == "MORE_DATA" for item in concepts)
    assert all(item["questions_answered"] == 1 for item in concepts)
    assert payload["curriculum"]["weak_concepts"] == []
    assert len(payload["curriculum"]["provisional_concepts"]) == 3


def test_general_quizzes_contribute_to_overall_but_not_curriculum_metrics(client):
    created = client.post(
        "/api/quiz",
        json={
            "learner_id": "learner-general",
            "topic": "Climate Change",
            "difficulty": "Easy",
            "question_type": "MCQ",
            "count": 3,
        },
    )
    assert created.status_code == 200
    quiz_id = created.json()["quiz_id"]
    submitted = client.post(f"/api/quiz/{quiz_id}/submit", json={"answers": {}})
    assert submitted.status_code == 200

    payload = client.get("/api/analytics/summary?learner_id=learner-general").json()
    assert payload["overall"]["attempt_count"] == 1
    assert payload["overall"]["questions_answered"] == 3
    assert payload["general"]["questions_answered"] == 3
    assert payload["curriculum"]["questions_answered"] == 0
    assert payload["curriculum"]["courses"] == []


def test_analytics_are_isolated_by_anonymous_browser_identifier(client):
    _complete_module_quiz(client, "learner-one", answers_correctly=True)

    one = client.get("/api/analytics/summary?learner_id=learner-one").json()
    two = client.get("/api/analytics/summary?learner_id=learner-two").json()

    assert one["overall"]["attempt_count"] == 1
    assert two["overall"]["attempt_count"] == 0


def test_quiz_create_rejects_invalid_learner_identifier(client):
    response = client.post(
        "/api/quiz/curriculum",
        json={
            "learner_id": "not safe!",
            "course_code": "1BAI402",
            "module_number": 1,
            "difficulty": "Easy",
            "count": 3,
        },
    )
    assert response.status_code == 422


def test_education_options_exposes_school_and_college_tracks(client):
    response = client.get("/api/education/options")
    assert response.status_code == 200
    payload = response.json()
    assert {item["code"] for item in payload["education_systems"]} == {"SCHOOL", "UNIVERSITY"}
    assert {item["board_code"] for item in payload["school"]["boards"]} == {
        "CBSE", "CISCE", "KARNATAKA_STATE"
    }
    assert payload["college"]["currently_loaded_programmes"][0]["program_code"] == "VTU-BE-AIML"


def test_school_profile_endpoint_saves_cbse_class_six_profile(client):
    response = client.post(
        "/api/profile/school",
        json={
            "board_code": "CBSE",
            "grade_code": "CLASS_6",
            "academic_session": "2026-27",
            "medium_of_instruction": "English",
            "student_name": "Learner",
            "institution_name": "Example School",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["profile"]["education_system"] == "SCHOOL"
    assert payload["profile"]["board_short_name"] == "CBSE"
    assert payload["profile"]["level_label"] == "Class 6"
    assert payload["coverage"]["status"] == "PARTIALLY_IMPORTED"
    assert payload["coverage"]["subject_count"] == 7
    assert payload["coverage"]["chapter_count"] == 34
    assert len(payload["subjects"]) == 7


def test_school_profile_endpoint_saves_cisce_isc_stream(client):
    response = client.post(
        "/api/profile/school",
        json={
            "board_code": "CISCE",
            "grade_code": "CLASS_11",
            "study_stream": "SCIENCE",
        },
    )
    assert response.status_code == 200
    assert response.json()["profile"]["stage_code"] == "ISC"
    assert response.json()["profile"]["study_stream"] == "SCIENCE"


def test_school_profile_endpoint_saves_karnataka_puc(client):
    response = client.post(
        "/api/profile/school",
        json={"board_code": "KARNATAKA_STATE", "grade_code": "PUC_I"},
    )
    assert response.status_code == 200
    profile = response.json()["profile"]
    assert profile["grade_number"] == 11
    assert profile["level_label"].startswith("PUC I")


def test_school_profile_endpoint_rejects_grade_mismatch(client):
    response = client.post(
        "/api/profile/school",
        json={"board_code": "CBSE", "grade_code": "PUC_I"},
    )
    assert response.status_code == 422


def test_school_profile_endpoint_rejects_invalid_session(client):
    response = client.post(
        "/api/profile/school",
        json={"board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026"},
    )
    assert response.status_code == 422


def test_school_curriculum_endpoint_returns_cbse_class6_reference_catalogue(client):
    response = client.get(
        "/api/school-curriculum",
        params={
            "board_code": "CBSE",
            "grade_code": "CLASS_6",
            "academic_session": "2026-27",
            "medium_of_instruction": "English",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["catalog_id"] == "CBSE-CLASS-6-2026-27-EN"
    assert len(payload["subjects"]) == 7
    assert sum(len(subject["chapters"]) for subject in payload["subjects"]) == 34


def test_school_curriculum_endpoint_rejects_unimported_class(client):
    response = client.get(
        "/api/school-curriculum",
        params={
            "board_code": "CBSE",
            "grade_code": "CLASS_7",
            "academic_session": "2026-27",
            "medium_of_instruction": "English",
        },
    )
    assert response.status_code == 404
    assert "CBSE Class 6" in response.json()["detail"]


def test_school_curriculum_endpoint_rejects_wrong_medium(client):
    response = client.get(
        "/api/school-curriculum",
        params={
            "board_code": "CBSE",
            "grade_code": "CLASS_6",
            "academic_session": "2026-27",
            "medium_of_instruction": "Kannada",
        },
    )
    assert response.status_code == 404


def test_school_profile_returns_partial_curriculum_coverage_for_cbse_class6(client):
    response = client.post(
        "/api/profile/school",
        json={
            "board_code": "CBSE",
            "grade_code": "CLASS_6",
            "academic_session": "2026-27",
            "medium_of_instruction": "English",
            "student_name": "Test Learner",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["profile"]["curriculum_status"] == "PARTIALLY_IMPORTED"
    assert payload["profile"]["subject_count"] == 7
    assert payload["coverage"]["status"] == "PARTIALLY_IMPORTED"
    assert payload["coverage"]["chapter_count"] == 34
    assert len(payload["subjects"]) == 7
    assert payload["coverage"]["question_bank_status"] == "NOT_IMPORTED"


def test_school_profile_keeps_other_class_as_profile_only(client):
    response = client.post(
        "/api/profile/school",
        json={
            "board_code": "CBSE",
            "grade_code": "CLASS_7",
            "academic_session": "2026-27",
            "medium_of_instruction": "English",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["profile"]["curriculum_status"] == "PROFILE_ONLY"
    assert payload["coverage"]["status"] == "NOT_IMPORTED"
    assert payload["subjects"] == []


def test_education_options_lists_exact_imported_school_catalogue_scope(client):
    response = client.get("/api/education/options")
    assert response.status_code == 200
    loaded = response.json()["school"]["loaded_reference_catalogues"]
    assert len(loaded) == 1
    assert loaded[0]["board_code"] == "CBSE"
    assert loaded[0]["grade_code"] == "CLASS_6"
    assert loaded[0]["academic_session"] == "2026-27"
    assert loaded[0]["medium_of_instruction"] == "English"
