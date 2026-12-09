"""In-memory quiz performance aggregation for EcoQuiz AI.

The service intentionally receives plain attempt dictionaries. It has no database
or framework dependency, which keeps this milestone easy to test and migrate later.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Iterable

MIN_CONCEPT_QUESTIONS_FOR_CLASSIFICATION = 2


def build_attempt_record(
    *,
    learner_id: str,
    quiz_id: str,
    session: dict[str, Any],
    result: dict[str, Any],
) -> dict[str, Any]:
    """Create a minimal analytics record without retaining selected/correct answers."""
    question_results = []
    for item in result.get("results", []):
        question_results.append(
            {
                "question_id": item.get("question_id"),
                "topic": session.get("topic"),
                "course_code": item.get("course_code") or session.get("course_code"),
                "course_title": session.get("course_title"),
                "semester": session.get("semester"),
                "module_number": item.get("module_number") or session.get("module_number"),
                "module_title": item.get("module_title") or session.get("module_title"),
                "concept": item.get("concept"),
                "concept_id": item.get("concept_id"),
                "topic_id": item.get("topic_id") or session.get("topic_id"),
                "chapter_id": item.get("chapter_id"),
                "chapter_title": item.get("chapter_title"),
                "education_system": item.get("education_system") or session.get("education_system"),
                "board_code": item.get("board_code") or session.get("board_code"),
                "grade_code": item.get("grade_code") or session.get("grade_code"),
                "is_correct": bool(item.get("is_correct")),
                "difficulty": session.get("difficulty"),
                "question_type": session.get("question_type"),
            }
        )

    return {
        "attempt_id": quiz_id,
        "learner_id": learner_id,
        "mode": session.get("mode", "GENERAL"),
        "topic": session.get("topic"),
        "course_code": session.get("course_code"),
        "course_title": session.get("course_title"),
        "semester": session.get("semester"),
        "pathway_code": session.get("pathway_code"),
        "module_number": session.get("module_number"),
        "module_title": session.get("module_title"),
        "topic_id": session.get("topic_id"),
        "education_system": session.get("education_system"),
        "board_code": session.get("board_code"),
        "grade_code": session.get("grade_code"),
        "academic_session": session.get("academic_session"),
        "medium_of_instruction": session.get("medium_of_instruction"),
        "difficulty": session.get("difficulty"),
        "learner_stage": session.get("learner_stage"),
        "score": result.get("score", 0),
        "total": result.get("total", len(question_results)),
        "accuracy_percent": round(float(result.get("accuracy", 0)) * 100, 1),
        "completed_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "question_results": question_results,
    }


def _metrics(attempts: list[dict[str, Any]], questions: list[dict[str, Any]]) -> dict[str, Any]:
    correct = sum(1 for question in questions if question.get("is_correct"))
    total = len(questions)
    return {
        "attempt_count": len({attempt.get("attempt_id") for attempt in attempts}),
        "questions_answered": total,
        "correct_answers": correct,
        "accuracy_percent": round((correct / total) * 100, 1) if total else 0.0,
    }


def _concept_status(question_count: int, accuracy: float) -> tuple[str, str]:
    if question_count < MIN_CONCEPT_QUESTIONS_FOR_CLASSIFICATION:
        return "MORE_DATA", "More practice needed"
    if accuracy < 60:
        return "NEEDS_REVIEW", "Needs review"
    if accuracy < 80:
        return "DEVELOPING", "Developing"
    return "STRONG", "Strong"


def _concept_recommendation(status: str, module_title: str | None) -> str:
    module = module_title or "this module"
    if status == "NEEDS_REVIEW":
        return f"Revisit {module}, review the explanations, and try another focused module quiz."
    if status == "DEVELOPING":
        return f"Review the missed answers in {module}, then practise this concept again."
    if status == "STRONG":
        return "Keep this concept fresh with a later mixed practice quiz."
    return "There is not enough evidence to classify this concept yet. Try another quiz covering it."


def _summarise_concepts(
    question_rows: list[dict[str, Any]],
    *,
    course_code: str,
    course_title: str,
    module_number: int,
    module_title: str,
) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in question_rows:
        concept = row.get("concept")
        if isinstance(concept, str) and concept.strip():
            grouped[concept].append(row)

    summaries = []
    for concept, rows in grouped.items():
        total = len(rows)
        correct = sum(1 for row in rows if row.get("is_correct"))
        accuracy = round(correct / total * 100, 1) if total else 0.0
        status, status_label = _concept_status(total, accuracy)
        summaries.append(
            {
                "concept": concept,
                "course_code": course_code,
                "course_title": course_title,
                "module_number": module_number,
                "module_title": module_title,
                "questions_answered": total,
                "correct_answers": correct,
                "incorrect_answers": total - correct,
                "accuracy_percent": accuracy,
                "status": status,
                "status_label": status_label,
                "recommendation": _concept_recommendation(status, module_title),
            }
        )

    summaries.sort(key=lambda item: (item["accuracy_percent"], item["concept"].casefold()))
    return summaries


def build_performance_summary(attempts: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Build learner-level, course, module and concept analytics from attempts."""
    attempt_list = list(attempts)
    all_question_rows = [
        row
        for attempt in attempt_list
        for row in attempt.get("question_results", [])
    ]
    overall = _metrics(attempt_list, all_question_rows)

    curriculum_attempts = [attempt for attempt in attempt_list if attempt.get("mode") == "CURRICULUM"]
    general_attempts = [attempt for attempt in attempt_list if attempt.get("mode") != "CURRICULUM"]
    curriculum_rows = [
        row
        for attempt in curriculum_attempts
        for row in attempt.get("question_results", [])
        if row.get("course_code") and row.get("module_number") is not None and row.get("concept")
    ]
    general_rows = [
        row
        for attempt in general_attempts
        for row in attempt.get("question_results", [])
    ]

    course_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in curriculum_rows:
        course_groups[row["course_code"]].append(row)

    courses = []
    all_concepts = []
    for course_code, course_rows in sorted(course_groups.items()):
        course_title = next(
            (row.get("course_title") for row in course_rows if row.get("course_title")),
            course_code,
        )
        course_attempt_ids = {
            attempt["attempt_id"]
            for attempt in curriculum_attempts
            if any(row.get("course_code") == course_code for row in attempt.get("question_results", []))
        }
        course_correct = sum(1 for row in course_rows if row.get("is_correct"))
        course_total = len(course_rows)
        module_groups: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for row in course_rows:
            try:
                module_groups[int(row["module_number"])].append(row)
            except (TypeError, ValueError):
                continue

        modules = []
        for module_number, module_rows in sorted(module_groups.items()):
            module_title = next(
                (row.get("module_title") for row in module_rows if row.get("module_title")),
                f"Module {module_number}",
            )
            module_attempt_ids = {
                attempt["attempt_id"]
                for attempt in curriculum_attempts
                if any(
                    row.get("course_code") == course_code
                    and row.get("module_number") == module_number
                    for row in attempt.get("question_results", [])
                )
            }
            module_correct = sum(1 for row in module_rows if row.get("is_correct"))
            module_total = len(module_rows)
            concepts = _summarise_concepts(
                module_rows,
                course_code=course_code,
                course_title=course_title,
                module_number=module_number,
                module_title=module_title,
            )
            all_concepts.extend(concepts)
            modules.append(
                {
                    "module_number": module_number,
                    "module_title": module_title,
                    "attempt_count": len(module_attempt_ids),
                    "questions_answered": module_total,
                    "correct_answers": module_correct,
                    "accuracy_percent": round(module_correct / module_total * 100, 1) if module_total else 0.0,
                    "concepts": concepts,
                }
            )

        courses.append(
            {
                "course_code": course_code,
                "course_title": course_title,
                "semester": next((row.get("semester") for row in course_rows if row.get("semester") is not None), None),
                "attempt_count": len(course_attempt_ids),
                "questions_answered": course_total,
                "correct_answers": course_correct,
                "accuracy_percent": round(course_correct / course_total * 100, 1) if course_total else 0.0,
                "modules": modules,
            }
        )

    all_concepts.sort(key=lambda item: (item["accuracy_percent"], item["course_code"], item["module_number"], item["concept"].casefold()))
    weak_concepts = [item for item in all_concepts if item["status"] == "NEEDS_REVIEW"]
    provisional_concepts = [
        item for item in all_concepts
        if item["status"] == "MORE_DATA" and item["incorrect_answers"] > 0
    ]

    # EVS-specific topic and concept analytics. This is the active learning domain;
    # historical curriculum records remain separate and are no longer created by the API.
    evs_attempts = [attempt for attempt in attempt_list if attempt.get("mode") == "EVS"]
    evs_question_rows = [
        row for attempt in evs_attempts for row in attempt.get("question_results", [])
    ]
    evs_topic_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in evs_question_rows:
        topic_key = str(row.get("topic_id") or row.get("topic") or "environmental-studies")
        evs_topic_groups[topic_key].append(row)

    evs_topics = []
    evs_concepts = []
    for topic_key, topic_rows in sorted(evs_topic_groups.items()):
        topic_label = next(
            (row.get("topic") for row in topic_rows if row.get("topic")), topic_key.replace("-", " ").title()
        )
        total = len(topic_rows)
        correct = sum(1 for row in topic_rows if row.get("is_correct"))
        accuracy = round(correct / total * 100, 1) if total else 0.0
        concept_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in topic_rows:
            concept_key = str(row.get("concept_id") or row.get("concept") or topic_key)
            concept_groups[concept_key].append(row)

        topic_concepts = []
        for concept_key, concept_rows in concept_groups.items():
            concept_label = next(
                (row.get("concept") for row in concept_rows if row.get("concept")), concept_key.replace("-", " ").title()
            )
            concept_total = len(concept_rows)
            concept_correct = sum(1 for row in concept_rows if row.get("is_correct"))
            concept_accuracy = round(concept_correct / concept_total * 100, 1) if concept_total else 0.0
            status, status_label = _concept_status(concept_total, concept_accuracy)
            chapter_title = next((row.get("chapter_title") for row in concept_rows if row.get("chapter_title")), None)
            recommendation = (
                f"Revisit {concept_label} in {topic_label}, review the explanations, and try another focused EVS quiz."
                if status == "NEEDS_REVIEW" else
                f"Review missed questions about {concept_label}, then practise it again."
                if status == "DEVELOPING" else
                "Keep this EVS concept fresh with another practice set."
                if status == "STRONG" else
                "There is not enough evidence to classify this concept. Try another topic quiz."
            )
            summary = {
                "topic_id": topic_key, "topic": topic_label,
                "concept_id": concept_key, "concept": concept_label,
                "chapter_title": chapter_title,
                "questions_answered": concept_total, "correct_answers": concept_correct,
                "incorrect_answers": concept_total - concept_correct,
                "accuracy_percent": concept_accuracy, "status": status,
                "status_label": status_label, "recommendation": recommendation,
            }
            topic_concepts.append(summary)
            evs_concepts.append(summary)

        topic_concepts.sort(key=lambda item: (item["accuracy_percent"], item["concept"].casefold()))
        topic_attempt_ids = {
            attempt.get("attempt_id") for attempt in evs_attempts
            if any(
                str(row.get("topic_id") or row.get("topic") or "environmental-studies") == topic_key
                for row in attempt.get("question_results", [])
            )
        }
        evs_topics.append({
            "topic_id": topic_key, "topic": topic_label,
            "chapter_title": next((row.get("chapter_title") for row in topic_rows if row.get("chapter_title")), None),
            "attempt_count": len(topic_attempt_ids),
            "questions_answered": total, "correct_answers": correct,
            "accuracy_percent": accuracy, "concepts": topic_concepts,
        })

    evs_concepts.sort(key=lambda item: (item["accuracy_percent"], item["topic"].casefold(), item["concept"].casefold()))
    evs_weak = [item for item in evs_concepts if item["status"] == "NEEDS_REVIEW"]
    evs_provisional = [item for item in evs_concepts if item["status"] == "MORE_DATA" and item["incorrect_answers"] > 0]

    recent_attempts = sorted(
        attempt_list,
        key=lambda attempt: attempt.get("completed_at", ""),
        reverse=True,
    )[:10]
    recent = [
        {
            "attempt_id": attempt.get("attempt_id"),
            "mode": attempt.get("mode", "GENERAL"),
            "label": attempt.get("course_title") or attempt.get("topic") or "Practice quiz",
            "course_code": attempt.get("course_code"),
            "module_title": attempt.get("module_title"),
            "education_system": attempt.get("education_system"),
            "score": attempt.get("score", 0),
            "total": attempt.get("total", 0),
            "accuracy_percent": attempt.get("accuracy_percent", 0.0),
            "completed_at": attempt.get("completed_at"),
        }
        for attempt in recent_attempts
    ]

    from src.analytics.learning_plan_service import build_personalized_learning_plan
    learning_plan = build_personalized_learning_plan(attempt_list)

    return {
        "storage_mode": "IN_MEMORY",
        "retention_note": (
            "Analytics are associated with this browser's anonymous local identifier and are kept in API memory. "
            "They are cleared when the backend process restarts; there is no account or database persistence yet."
        ),
        "minimum_concept_sample_size": MIN_CONCEPT_QUESTIONS_FOR_CLASSIFICATION,
        "overall": overall,
        "curriculum": {
            **_metrics(curriculum_attempts, curriculum_rows),
            "courses": courses,
            "concepts": all_concepts,
            "weak_concepts": weak_concepts,
            "provisional_concepts": provisional_concepts,
        },
        "general": _metrics(general_attempts, general_rows),
        "learning_plan": learning_plan,
        "evs": {
            **_metrics(evs_attempts, evs_question_rows),
            "topics": evs_topics,
            "concepts": evs_concepts,
            "weak_concepts": evs_weak,
            "provisional_concepts": evs_provisional,
        },
        "recent_attempts": recent,
    }
