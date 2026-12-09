"""Role, authentication, guardian consent and persistent progress tests."""
import os
import pytest
from fastapi.testclient import TestClient

from backend.app.main import AI_GLOBAL_USAGE, AI_IP_USAGE, AI_USAGE, QUIZ_ATTEMPTS, QUIZ_SESSIONS, AI_DRAFT_STORE, app
from src.chatbot.evs_tutor_service import TUTOR_SESSIONS
from src.database import account_store


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("APP_ENV", "test")
    account_store.configure_database_for_tests()
    QUIZ_ATTEMPTS.clear()
    QUIZ_SESSIONS.clear()
    AI_USAGE.clear(); AI_IP_USAGE.clear(); AI_GLOBAL_USAGE.clear()
    TUTOR_SESSIONS.clear()
    with TestClient(app) as test_client:
        yield test_client
    account_store.clear_database_for_tests()
    AI_USAGE.clear(); AI_IP_USAGE.clear(); AI_GLOBAL_USAGE.clear()
    TUTOR_SESSIONS.clear()


def register_and_login(client, *, role="PARENT", email="parent@example.com"):
    registered = client.post("/api/auth/register", json={
        "email": email, "password": "very-strong-password-123", "display_name": "Test Adult", "role": role,
    })
    assert registered.status_code == 200, registered.text
    assert "password_hash" not in registered.json()["user"]
    response = client.post("/api/auth/login", json={"email": email, "password": "very-strong-password-123"})
    assert response.status_code == 200, response.text
    assert "httponly" in response.headers.get("set-cookie", "").lower()
    return response.json()["user"]


def create_school_child(client, *, display_name="Learner One"):
    response = client.post("/api/parent/children", json={
        "display_name": display_name,
        "education_system": "SCHOOL",
        "development_attestation": True,
        "profile": {
            "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
            "medium_of_instruction": "English", "student_name": display_name,
        },
    })
    assert response.status_code == 200, response.text
    return response.json()["child"]


def test_register_and_login_creates_parent_account_with_opaque_session(client):
    user = register_and_login(client)
    assert user["role"] == "PARENT"
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["authenticated"] is True
    assert me.json()["user"]["id"] == user["id"]
    assert me.json()["children"] == []


def test_password_length_and_duplicate_email_are_rejected(client):
    short = client.post("/api/auth/register", json={
        "email": "short@example.com", "password": "tiny", "display_name": "Parent", "role": "PARENT",
    })
    assert short.status_code == 422
    register_and_login(client)
    duplicate = client.post("/api/auth/register", json={
        "email": "PARENT@example.com", "password": "very-strong-password-123", "display_name": "Again", "role": "PARENT",
    })
    assert duplicate.status_code == 422


def test_student_profiles_are_parent_managed_and_selected_profile_persists_quiz_attempts(client):
    register_and_login(client)
    child = create_school_child(client)
    assert child["consent_status"] == "DEV_ATTESTED_NOT_VERIFIED"

    selected = client.post(f"/api/parent/children/{child['id']}/select", json={})
    assert selected.status_code == 200
    me = client.get("/api/auth/me").json()
    assert me["active_student"]["id"] == child["id"]

    options = client.get("/api/evs/options", params={
        "education_system": "SCHOOL", "board_code": "CBSE", "grade_code": "CLASS_6",
        "academic_session": "2026-27", "medium_of_instruction": "English",
    }).json()
    topic_id = options["topics"][0]["topic_id"]
    quiz = client.post("/api/quiz/evs", json={
        "education_system": "SCHOOL", "topic_id": topic_id, "difficulty": "Easy",
        "question_type": "Mixed", "count": 3, "board_code": "CBSE", "grade_code": "CLASS_6",
        "academic_session": "2026-27", "medium_of_instruction": "English",
    })
    assert quiz.status_code == 200, quiz.text
    quiz_data = quiz.json()
    submitted = client.post(f"/api/quiz/{quiz_data['quiz_id']}/submit", json={"answers": {}})
    assert submitted.status_code == 200
    assert submitted.json()["persisted_to_account"] is True

    summary = client.get("/api/analytics/summary").json()
    assert summary["storage_mode"] == "DATABASE"
    assert summary["overall"]["attempt_count"] == 1


def test_educator_can_only_view_students_after_parent_grants_access(client):
    educator = TestClient(app)
    parent = TestClient(app)
    with educator, parent:
        register_and_login(educator, role="EDUCATOR", email="teacher@example.com")
        register_and_login(parent, role="PARENT", email="guardian@example.com")
        classroom = educator.post("/api/educator/classrooms", json={
            "class_name": "Grade 6 EVS", "school_name": "Example School",
        })
        assert classroom.status_code == 200
        code = classroom.json()["invite_code"]
        child = create_school_child(parent, display_name="Learner Two")

        denied = educator.get(f"/api/educator/classrooms/{classroom.json()['classroom']['id']}/students")
        assert denied.status_code == 200
        assert denied.json()["students"] == []

        no_consent = parent.post(f"/api/parent/children/{child['id']}/educator-access", json={
            "invite_code": code, "consent_to_share": False,
        })
        assert no_consent.status_code == 422
        granted = parent.post(f"/api/parent/children/{child['id']}/educator-access", json={
            "invite_code": code, "consent_to_share": True,
        })
        assert granted.status_code == 200
        access_list = parent.get(f"/api/parent/children/{child['id']}/educator-access")
        assert access_list.status_code == 200
        assert len(access_list.json()["access"]) == 1

        roster = educator.get(f"/api/educator/classrooms/{classroom.json()['classroom']['id']}/students")
        assert roster.status_code == 200
        assert len(roster.json()["students"]) == 1
        progress = educator.get(f"/api/educator/students/{child['id']}/progress")
        assert progress.status_code == 200


def test_parent_can_revoke_educator_access_and_educator_loses_progress_access(client):
    educator = TestClient(app)
    parent = TestClient(app)
    with educator, parent:
        register_and_login(educator, role="EDUCATOR", email="teacher2@example.com")
        register_and_login(parent, email="guardian2@example.com")
        classroom = educator.post("/api/educator/classrooms", json={"class_name": "Class 6"}).json()
        child = create_school_child(parent, display_name="Learner Three")
        access = parent.post(f"/api/parent/children/{child['id']}/educator-access", json={
            "invite_code": classroom["invite_code"], "consent_to_share": True,
        }).json()["access"]
        revoked = parent.delete(f"/api/parent/children/{child['id']}/educator-access/{access['id']}")
        assert revoked.status_code == 200
        denied = educator.get(f"/api/educator/students/{child['id']}/progress")
        assert denied.status_code == 403


def test_educator_cannot_create_parent_managed_student_profile(client):
    register_and_login(client, role="EDUCATOR", email="teacher3@example.com")
    response = client.post("/api/parent/children", json={
        "display_name": "Learner", "education_system": "SCHOOL", "development_attestation": True,
        "profile": {"board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27", "medium_of_instruction": "English"},
    })
    assert response.status_code == 403


def test_parent_cannot_select_another_parents_child(client):
    parent_one = TestClient(app)
    parent_two = TestClient(app)
    with parent_one, parent_two:
        register_and_login(parent_one, email="one@example.com")
        register_and_login(parent_two, email="two@example.com")
        child = create_school_child(parent_one, display_name="Private learner")
        response = parent_two.post(f"/api/parent/children/{child['id']}/select", json={})
        assert response.status_code == 403


def test_child_profile_creation_is_blocked_in_production_until_verifiable_consent_provider(monkeypatch):
    from src.database.account_store import create_child_profile
    monkeypatch.setenv("APP_ENV", "production")
    with pytest.raises(RuntimeError, match="verifiable parental-consent provider"):
        create_child_profile(parent_user_id="not-used", display_name="Learner", education_system="SCHOOL",
                             profile_data={}, development_attestation=True)


def test_parent_child_deletion_erases_persistent_and_transient_learning_data(client):
    register_and_login(client)
    child = create_school_child(client, display_name="Erase Me")
    child_id = child["id"]
    AI_DRAFT_STORE.add_set(draft_id="erase-draft", learner_id=child_id, context={}, questions=[{"question": "draft"}], generation={})
    TUTOR_SESSIONS["erase-tutor"] = {"learner_id": child_id, "topic_id": "test", "messages": []}
    QUIZ_SESSIONS["erase-quiz"] = {"learner_id": child_id, "mode": "EVS", "questions": [], "result": None}
    QUIZ_ATTEMPTS.append({"learner_id": child_id, "attempt_id": "erase-attempt"})

    deleted = client.delete(f"/api/parent/children/{child_id}")
    assert deleted.status_code == 200
    assert client.get("/api/parent/children").json()["children"] == []
    assert AI_DRAFT_STORE.list_for_learner(child_id) == []
    assert all(item.get("learner_id") != child_id for item in TUTOR_SESSIONS.values())
    assert "erase-quiz" not in QUIZ_SESSIONS
    assert all(item.get("learner_id") != child_id for item in QUIZ_ATTEMPTS)


def test_educator_account_can_access_review_queue_but_parent_cannot(client):
    register_and_login(client, role="PARENT", email="review-parent@example.com")
    assert client.get("/api/educator/question-drafts/review-queue").status_code == 403
    client.post("/api/auth/logout", json={})
    register_and_login(client, role="EDUCATOR", email="review-teacher@example.com")
    response = client.get("/api/educator/question-drafts/review-queue")
    assert response.status_code == 200
    assert "drafts" in response.json()


def test_account_session_and_completed_quiz_analytics_survive_api_restart(tmp_path, monkeypatch):
    from src.database.account_store import configure_database_for_tests, AUTH_COOKIE_NAME
    from fastapi.testclient import TestClient as Client
    db_file = tmp_path / "phase17-persist.sqlite3"
    monkeypatch.setenv("APP_ENV", "test")
    configure_database_for_tests(f"sqlite+pysqlite:///{db_file.as_posix()}")

    first = Client(app)
    with first:
        register_and_login(first, email="persist@example.com")
        child = create_school_child(first, display_name="Persistent learner")
        first.post(f"/api/parent/children/{child['id']}/select", json={})
        options = first.get("/api/evs/options", params={
            "education_system": "SCHOOL", "board_code": "CBSE", "grade_code": "CLASS_6",
            "academic_session": "2026-27", "medium_of_instruction": "English",
        }).json()
        quiz = first.post("/api/quiz/evs", json={
            "education_system": "SCHOOL", "topic_id": options["topics"][0]["topic_id"],
            "difficulty": "Easy", "question_type": "Mixed", "count": 3,
            "board_code": "CBSE", "grade_code": "CLASS_6", "academic_session": "2026-27",
            "medium_of_instruction": "English",
        }).json()
        assert first.post(f"/api/quiz/{quiz['quiz_id']}/submit", json={"answers": {}}).status_code == 200
        cookie_value = first.cookies.get(AUTH_COOKIE_NAME)

    second = Client(app)
    second.cookies.set(AUTH_COOKIE_NAME, cookie_value)
    with second:
        me = second.get("/api/auth/me")
        assert me.status_code == 200
        assert me.json()["active_student"]["id"] == child["id"]
        summary = second.get("/api/analytics/summary").json()
        assert summary["storage_mode"] == "DATABASE"
        assert summary["overall"]["attempt_count"] == 1
