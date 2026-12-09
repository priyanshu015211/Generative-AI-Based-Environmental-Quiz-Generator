"""Real MySQL schema and account/learner/quiz persistence smoke test for CI."""
from __future__ import annotations

import os
import uuid

import pytest

from src.database import account_store


@pytest.mark.skipif(not os.getenv("ECOQUIZ_MYSQL_TEST_URL"), reason="requires a real MySQL 8 service")
def test_mysql_schema_auth_learner_and_quiz_persistence_roundtrip(monkeypatch):
    database_url = os.environ["ECOQUIZ_MYSQL_TEST_URL"]
    monkeypatch.setenv("APP_ENV", "test")
    account_store.configure_database_for_tests(database_url)

    suffix = uuid.uuid4().hex[:12]
    email = f"phase18-{suffix}@example.test"
    parent = account_store.register_account(
        email=email,
        password="Phase18-Integration-Password!",
        display_name="Synthetic CI Parent",
        role="PARENT",
    )
    authenticated_user, token, _csrf = account_store.login_account(
        email=email, password="Phase18-Integration-Password!",
    )
    assert authenticated_user["id"] == parent["id"]
    assert account_store.get_auth_context(token)["user"]["id"] == parent["id"]

    learner = account_store.create_child_profile(
        parent_user_id=parent["id"],
        display_name="Synthetic CI Learner",
        education_system="SCHOOL",
        profile_data={"board": "TEST", "grade": 6, "scope": "synthetic"},
        development_attestation=True,
    )
    verification_token = account_store.issue_account_action_token(
        user_id=parent["id"], purpose="VERIFY_EMAIL", ttl_minutes=60,
    )
    attempt_id = f"phase18-{suffix}"
    assert account_store.persist_quiz_attempt(
        student_profile_id=learner["id"],
        attempt_record={
            "attempt_id": attempt_id,
            "score": 1,
            "total": 1,
            "accuracy_percent": 100,
            "topic": "Environmental conservation",
            "education_system": "SCHOOL",
        },
    ) is True

    # Recreate the SQLAlchemy engine to prove records survive application DB reconnection.
    account_store.configure_database_for_tests(database_url)
    assert account_store.get_auth_context(token)["user"]["id"] == parent["id"]
    assert account_store.verify_account_email_token(verification_token) is True
    children = account_store.list_children(parent["id"])
    assert any(child["id"] == learner["id"] for child in children)
    attempts = account_store.get_student_attempts(learner["id"])
    assert any(item.get("attempt_id") == attempt_id for item in attempts)
