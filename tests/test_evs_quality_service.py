import json
from pathlib import Path

import pytest

from src.curriculum.evs_quality_service import audit_question_bank, derive_learner_stage, get_stage_policy
from src.curriculum.evs_service import select_evs_questions

ROOT = Path(__file__).resolve().parents[1]


def test_learner_stage_mapping_covers_school_and_college():
    assert derive_learner_stage("SCHOOL", 1) == "EARLY_FOUNDATION"
    assert derive_learner_stage("SCHOOL", 4) == "FOUNDATION"
    assert derive_learner_stage("SCHOOL", 6) == "MIDDLE"
    assert derive_learner_stage("SCHOOL", 10) == "SECONDARY"
    assert derive_learner_stage("SCHOOL", 12) == "SENIOR_SECONDARY"
    assert derive_learner_stage("UNIVERSITY") == "COLLEGE"


def test_invalid_grade_is_rejected():
    with pytest.raises(ValueError):
        derive_learner_stage("SCHOOL", 13)


def test_middle_school_policy_excludes_hard_questions():
    questions = [
        {"question_id": "a", "topic_id": "t", "difficulty": "Easy"},
        {"question_id": "b", "topic_id": "t", "difficulty": "Medium"},
        {"question_id": "c", "topic_id": "t", "difficulty": "Medium"},
        {"question_id": "d", "topic_id": "t", "difficulty": "Hard"},
    ]
    selected = select_evs_questions(questions, topic_id="t", count=3, learner_stage="MIDDLE", rng=__import__("random").Random(3))
    assert len(selected) == 3
    assert all(row["difficulty"] in {"Easy", "Medium"} for row in selected)


def test_secondary_policy_allows_medium_and_hard_only():
    policy = get_stage_policy("SECONDARY")
    assert policy["allowed_difficulties"] == ["Medium", "Hard"]


def test_middle_school_rejects_hard_difficulty_request():
    questions = [{"question_id": str(i), "topic_id": "t", "difficulty": "Easy"} for i in range(3)]
    with pytest.raises(ValueError, match="Middle school"):
        select_evs_questions(questions, topic_id="t", preferred_difficulty="Hard", count=3, learner_stage="MIDDLE")


def test_college_bank_automated_audit_passes_but_keeps_human_review_pending():
    questions = json.loads((ROOT / "data/questions.json").read_text(encoding="utf-8"))
    result = audit_question_bank(questions)
    assert result["automated_status"] == "AUTOMATED_QA_PASSED"
    assert result["automated_issue_count"] == 0
    assert result["human_review_status"] == "PENDING"
    assert result["human_review_pending_count"] == 105


def test_audit_detects_duplicate_ids_and_wrong_answers():
    rows = [
        {"question_id": "duplicate", "question": "Question A", "type": "MCQ", "difficulty": "Easy", "options": ["A", "B"], "answer": "C", "explanation": "Explanation", "editorial_status": "DRAFT_REVIEW_REQUIRED"},
        {"question_id": "duplicate", "question": "Question B", "type": "MCQ", "difficulty": "Easy", "options": ["A", "B"], "answer": "A", "explanation": "Explanation", "editorial_status": "DRAFT_REVIEW_REQUIRED"},
    ]
    report = audit_question_bank(rows)
    assert report["automated_issue_count"] >= 2
    assert any("duplicate question_id" in item for item in report["issues"])
    assert any("correct answer is not one of the options" in item for item in report["issues"])
