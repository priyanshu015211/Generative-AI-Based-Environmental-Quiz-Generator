"""Adaptive EVS learning-plan recommendations derived from completed attempts."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable

from src.curriculum.evs_quality_service import STAGE_POLICIES


def _recommended_difficulty(stage: str, accuracy: float | None, sample_size: int, previous: str | None) -> str:
    allowed = STAGE_POLICIES.get(stage, STAGE_POLICIES["COLLEGE"])["allowed_difficulties"]
    if not previous or previous not in allowed:
        return allowed[0]
    index = allowed.index(previous)
    if sample_size >= 5 and accuracy is not None:
        if accuracy >= 85 and index < len(allowed) - 1:
            return allowed[index + 1]
        if accuracy < 55 and index > 0:
            return allowed[index - 1]
    return previous


def build_personalized_learning_plan(attempts: Iterable[dict[str, Any]], learner_stage: str | None = None) -> dict[str, Any]:
    rows = [item for item in attempts if item.get("mode") == "EVS"]
    question_rows = [row for attempt in rows for row in attempt.get("question_results", [])]
    stage = learner_stage or next((item.get("learner_stage") for item in reversed(rows) if item.get("learner_stage")), "COLLEGE")
    if stage not in STAGE_POLICIES:
        stage = "COLLEGE"
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in question_rows:
        key = str(row.get("topic_id") or row.get("topic") or "environmental-studies")
        groups[key].append(row)

    topic_metrics = []
    for topic_id, topic_rows in groups.items():
        total = len(topic_rows)
        correct = sum(1 for row in topic_rows if row.get("is_correct"))
        accuracy = round(correct / total * 100, 1) if total else 0.0
        label = next((row.get("topic") for row in topic_rows if row.get("topic")), topic_id.replace("-", " ").title())
        previous_attempt = next((attempt for attempt in reversed(rows) if any(str(r.get("topic_id") or r.get("topic") or "environmental-studies") == topic_id for r in attempt.get("question_results", []))), {})
        difficulty = _recommended_difficulty(stage, accuracy, total, previous_attempt.get("difficulty"))
        if total < 3:
            priority = "BUILD_BASELINE"
            rationale = "Complete another short practice set so EcoQuiz can estimate your understanding."
        elif accuracy < 60:
            priority = "HIGH"
            rationale = "Accuracy is below 60%; revisit the explanations and practise this topic again."
        elif accuracy < 80:
            priority = "MEDIUM"
            rationale = "Review missed answers and consolidate the concepts in this topic."
        else:
            priority = "MAINTAIN"
            rationale = "Your recent accuracy is strong; use a harder set when available to maintain progress."
        concept_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in topic_rows:
            concept_key = str(row.get("concept_id") or row.get("concept") or topic_id)
            concept_groups[concept_key].append(row)
        concept_recommendations = []
        for concept_key, concept_rows in concept_groups.items():
            concept_total = len(concept_rows)
            concept_correct = sum(1 for row in concept_rows if row.get("is_correct"))
            concept_accuracy = round(concept_correct / concept_total * 100, 1) if concept_total else 0.0
            concept_label = next((row.get("concept") for row in concept_rows if row.get("concept")), concept_key.replace("-", " ").title())
            if concept_total < 2:
                concept_status = "MORE_DATA"
            elif concept_accuracy < 60:
                concept_status = "NEEDS_REVIEW"
            elif concept_accuracy < 80:
                concept_status = "DEVELOPING"
            else:
                concept_status = "STRONG"
            if concept_status in {"NEEDS_REVIEW", "DEVELOPING"} or (concept_status == "MORE_DATA" and concept_correct < concept_total):
                concept_recommendations.append({
                    "concept_id": concept_key, "concept": concept_label,
                    "questions_answered": concept_total, "correct_answers": concept_correct,
                    "accuracy_percent": concept_accuracy, "status": concept_status,
                    "recommendation": f"Review {concept_label} within {label}, ask the EVS tutor for an example, then practise this topic again.",
                })
        concept_recommendations.sort(key=lambda item: (item["accuracy_percent"], item["concept"].casefold()))
        topic_metrics.append({
            "topic_id": topic_id, "topic": label, "questions_answered": total,
            "correct_answers": correct, "accuracy_percent": accuracy,
            "priority": priority, "recommended_difficulty": difficulty,
            "rationale": rationale, "concept_recommendations": concept_recommendations,
        })

    topic_metrics.sort(key=lambda item: ({"HIGH": 0, "MEDIUM": 1, "BUILD_BASELINE": 2, "MAINTAIN": 3}.get(item["priority"], 4), item["accuracy_percent"], -item["questions_answered"]))
    recent = sorted(rows, key=lambda item: item.get("completed_at", ""))[-8:]
    trend = [{
        "attempt_id": item.get("attempt_id"), "topic": item.get("topic"),
        "accuracy_percent": item.get("accuracy_percent", 0), "completed_at": item.get("completed_at"),
    } for item in recent]
    today = datetime.now(timezone.utc).date()
    active_dates = set()
    for attempt in rows:
        try:
            value = datetime.fromisoformat(str(attempt.get("completed_at", "")).replace("Z", "+00:00"))
            age_days = (today - value.astimezone(timezone.utc).date()).days
            if 0 <= age_days <= 6:
                active_dates.add(value.astimezone(timezone.utc).date().isoformat())
        except (ValueError, TypeError):
            continue
    total_questions = len(question_rows)
    overall_accuracy = round(sum(1 for item in question_rows if item.get("is_correct")) / total_questions * 100, 1) if total_questions else 0.0
    focus = [item for item in topic_metrics if item["priority"] in {"HIGH", "MEDIUM", "BUILD_BASELINE"}][:3]
    all_concept_recommendations = [
        {**concept, "topic_id": topic["topic_id"], "topic": topic["topic"]}
        for topic in topic_metrics for concept in topic.get("concept_recommendations", [])
    ]
    all_concept_recommendations.sort(key=lambda item: (item["accuracy_percent"], item["topic"].casefold()))
    actions = []
    for item in focus:
        actions.append({
            "topic_id": item["topic_id"], "topic": item["topic"],
            "priority": item["priority"], "difficulty": item["recommended_difficulty"],
            "actions": ["Review the concept explanation", "Ask the EVS tutor", "Complete a focused topic quiz", "Watch a related learning video"],
        })
    return {
        "learner_stage": stage, "attempt_count": len(rows),
        "questions_answered": total_questions, "accuracy_percent": overall_accuracy,
        "active_days_last_7": len(active_dates),
        "active_days_note": "Distinct UTC calendar days with a completed EVS quiz in the last seven days.",
        "topic_recommendations": topic_metrics,
        "priority_actions": actions,
        "concept_recommendations": all_concept_recommendations[:10],
        "accuracy_trend": trend,
        "adaptive_policy": {
            "minimum_sample_for_adjustment": 5,
            "advance_threshold_percent": 85,
            "step_down_threshold_percent": 55,
            "note": "Difficulty suggestions are advisory. A recommendation changes only one allowed difficulty step and does not override the learner-stage policy.",
        },
        "empty_state": not bool(rows),
    }
