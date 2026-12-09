"""Age-aware EVS question-bank policies and automated quality checks.

Automated checks cover structure, identifiers, answer/options consistency and
curriculum mappings. They do not certify scientific accuracy or replace an
educator's review; content remains explicitly marked until a human approves it.
"""
from __future__ import annotations

from collections import Counter
from typing import Any

VALID_TYPES = {"MCQ", "True/False", "Scenario-based"}
VALID_DIFFICULTIES = {"Easy", "Medium", "Hard"}

STAGE_POLICIES: dict[str, dict[str, Any]] = {
    "EARLY_FOUNDATION": {
        "label": "Early foundation (Classes 1–2)",
        "allowed_difficulties": ["Easy"],
        "recommended_question_types": ["MCQ", "True/False"],
        "language_guidance": "Use short sentences, concrete examples and familiar surroundings.",
    },
    "FOUNDATION": {
        "label": "Foundation (Classes 3–5)",
        "allowed_difficulties": ["Easy", "Medium"],
        "recommended_question_types": ["MCQ", "True/False", "Scenario-based"],
        "language_guidance": "Use clear wording and familiar examples from home, school and neighbourhood.",
    },
    "MIDDLE": {
        "label": "Middle school (Classes 6–8)",
        "allowed_difficulties": ["Easy", "Medium"],
        "recommended_question_types": ["MCQ", "True/False", "Scenario-based"],
        "language_guidance": "Build concepts through observation, simple cause-and-effect and everyday environmental choices.",
    },
    "SECONDARY": {
        "label": "Secondary school (Classes 9–10)",
        "allowed_difficulties": ["Medium", "Hard"],
        "recommended_question_types": ["MCQ", "True/False", "Scenario-based"],
        "language_guidance": "Emphasise linked systems, evidence, application and environmental problem-solving.",
    },
    "SENIOR_SECONDARY": {
        "label": "Senior secondary (Classes 11–12)",
        "allowed_difficulties": ["Medium", "Hard"],
        "recommended_question_types": ["MCQ", "True/False", "Scenario-based"],
        "language_guidance": "Use deeper environmental science, systems analysis and evidence-based reasoning.",
    },
    "COLLEGE": {
        "label": "College / university",
        "allowed_difficulties": ["Easy", "Medium", "Hard"],
        "recommended_question_types": ["MCQ", "True/False", "Scenario-based"],
        "language_guidance": "Use technical environmental terminology, case studies and applied analysis.",
    },
}


def derive_learner_stage(education_system: str, grade_number: int | None = None) -> str:
    if education_system == "UNIVERSITY":
        return "COLLEGE"
    if education_system != "SCHOOL" or grade_number is None:
        raise ValueError("A supported education system and, for school, a grade number are required.")
    if 1 <= grade_number <= 2:
        return "EARLY_FOUNDATION"
    if 3 <= grade_number <= 5:
        return "FOUNDATION"
    if 6 <= grade_number <= 8:
        return "MIDDLE"
    if 9 <= grade_number <= 10:
        return "SECONDARY"
    if 11 <= grade_number <= 12:
        return "SENIOR_SECONDARY"
    raise ValueError("School grade must be between 1 and 12.")


def get_stage_policy(stage: str) -> dict[str, Any]:
    if stage not in STAGE_POLICIES:
        raise ValueError(f"Unknown learner stage: {stage}")
    return {"learner_stage": stage, **STAGE_POLICIES[stage]}


def audit_question_bank(
    questions: list[dict[str, Any]],
    *,
    catalogue: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run deterministic QA and report human-review status separately."""
    issues: list[str] = []
    seen_ids: set[str] = set()
    seen_text: set[str] = set()
    type_counts: Counter[str] = Counter()
    difficulty_counts: Counter[str] = Counter()
    stage_counts: Counter[str] = Counter()
    topic_map = {
        row.get("topic_id"): row
        for row in (catalogue or {}).get("topics", [])
        if isinstance(row, dict) and row.get("topic_id")
    }
    source_ids = {
        row.get("source_id")
        for row in (catalogue or {}).get("sources", [])
        if isinstance(row, dict) and row.get("source_id")
    }

    for index, question in enumerate(questions, start=1):
        label = str(question.get("question_id") or f"Question {index}")
        qid = question.get("question_id")
        if not isinstance(qid, str) or not qid.strip():
            issues.append(f"{label}: missing question_id.")
        elif qid in seen_ids:
            issues.append(f"{label}: duplicate question_id.")
        else:
            seen_ids.add(qid)

        text = str(question.get("question") or "").strip()
        if not text:
            issues.append(f"{label}: question text is empty.")
        elif text.casefold() in seen_text:
            issues.append(f"{label}: duplicate question text.")
        else:
            seen_text.add(text.casefold())

        qtype = question.get("type")
        difficulty = question.get("difficulty")
        if qtype not in VALID_TYPES:
            issues.append(f"{label}: unsupported question type.")
        else:
            type_counts[qtype] += 1
        if difficulty not in VALID_DIFFICULTIES:
            issues.append(f"{label}: unsupported difficulty.")
        else:
            difficulty_counts[difficulty] += 1
        if not str(question.get("explanation") or "").strip():
            issues.append(f"{label}: explanation is missing.")

        options = question.get("options")
        answer = question.get("answer")
        if qtype == "True/False":
            if options not in ([], None) or answer not in {"True", "False"}:
                issues.append(f"{label}: invalid True/False answer/options.")
        elif qtype in {"MCQ", "Scenario-based"}:
            if not isinstance(options, list) or not 2 <= len(options) <= 5:
                issues.append(f"{label}: MCQ/scenario options must contain 2–5 choices.")
            elif len({str(option).strip().casefold() for option in options}) != len(options):
                issues.append(f"{label}: duplicate answer options.")
            elif answer not in options:
                issues.append(f"{label}: correct answer is not one of the options.")

        stage = question.get("learner_stage")
        if stage:
            stage_counts[str(stage)] += 1
            if stage not in STAGE_POLICIES:
                issues.append(f"{label}: unknown learner_stage.")
        if catalogue is not None:
            topic = topic_map.get(question.get("topic_id"))
            if topic is None:
                issues.append(f"{label}: topic_id is not present in the supplied catalogue.")
            else:
                concepts = {item.get("concept_id") for item in topic.get("concepts", []) if isinstance(item, dict)}
                if question.get("concept_id") not in concepts:
                    issues.append(f"{label}: concept_id is not present under its topic.")
            q_sources = question.get("source_ids")
            if not isinstance(q_sources, list) or not q_sources or not set(q_sources).issubset(source_ids):
                issues.append(f"{label}: source_ids are missing or not in the supplied catalogue.")

    pending = sum(
        1 for row in questions
        if row.get("editorial_status") not in {"APPROVED", "PUBLISHED"}
    )
    approved = len(questions) - pending
    return {
        "automated_status": "AUTOMATED_QA_PASSED" if not issues else "AUTOMATED_QA_ISSUES",
        "total_questions": len(questions),
        "automated_issue_count": len(issues),
        "issues": issues,
        "question_type_counts": dict(type_counts),
        "difficulty_counts": dict(difficulty_counts),
        "learner_stage_counts": dict(stage_counts),
        "human_review_status": "PENDING" if pending else "APPROVED",
        "human_review_pending_count": pending,
        "human_review_approved_count": approved,
        "note": "Automated checks validate structure and mappings only. Scientific accuracy, age suitability and source interpretation still require educator review.",
    }
