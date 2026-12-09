"""JSON-backed curriculum question bank with strict syllabus alignment checks.

Questions in this bank are original EcoQuiz practice drafts. The service only
exposes questions whose course, semester, pathway, module and concept can be
matched to a verified syllabus record.
"""

from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from src.validator import validate_questions

DEFAULT_QUESTION_BANK_PATH = (
    Path(__file__).resolve().parents[2]
    / "legacy"
    / "retired_question_banks"
    / "vtu_be_aiml_2025_sem4.json"
)
ALLOWED_TYPES = {"MCQ", "True/False", "Scenario-based"}
ALLOWED_DIFFICULTIES = {"Easy", "Medium", "Hard"}


def load_curriculum_question_bank(
    path: str | Path = DEFAULT_QUESTION_BANK_PATH,
) -> dict[str, Any]:
    """Load the curriculum-specific practice bank from JSON."""
    source_path = Path(path)
    try:
        with source_path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Curriculum question bank not found: {source_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Curriculum question bank contains invalid JSON: {source_path}") from exc

    if not isinstance(payload, dict) or not isinstance(payload.get("questions"), list):
        raise ValueError("Curriculum question bank must be an object with a questions array.")
    if not isinstance(payload.get("curriculum_code"), str):
        raise ValueError("Curriculum question bank must declare its curriculum_code.")
    return payload


def validate_curriculum_question_bank(
    question_bank: dict[str, Any],
    syllabus_catalog: dict[str, Any],
    curriculum_catalog: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Return questions that are valid and exactly aligned to verified syllabus topics.

    A question is not considered curriculum-linked just because its subject sounds
    similar. Its course, semester, pathway, module number and concept must all match
    the verified syllabus JSON.
    """
    if question_bank.get("curriculum_code") != syllabus_catalog.get("curriculum_code"):
        return [], ["Question bank curriculum_code does not match the detailed syllabus catalogue."]
    if question_bank.get("semester") != syllabus_catalog.get("semester"):
        return [], ["Question bank semester does not match the detailed syllabus catalogue."]
    if question_bank.get("source", {}).get("verification_status") != "VERIFIED":
        return [], ["Question bank source is not marked VERIFIED in the syllabus catalogue."]
    if curriculum_catalog is not None:
        if question_bank.get("curriculum_code") != curriculum_catalog.get("curriculum", {}).get("curriculum_code"):
            return [], ["Question bank curriculum_code does not match the loaded curriculum catalogue."]

    scheme_courses = {
        item.get("course_code"): item
        for item in (curriculum_catalog or {}).get("courses", [])
        if isinstance(item, dict) and item.get("course_code")
    }
    verified_courses = {
        course.get("course_code"): course
        for course in syllabus_catalog.get("courses", [])
        if isinstance(course, dict)
        and course.get("verification_status") == "VERIFIED"
        and isinstance(course.get("modules"), list)
        and course.get("modules")
    }
    raw_questions = question_bank.get("questions", [])
    structurally_valid, structural_issue_count = validate_questions(
        [item.copy() for item in raw_questions if isinstance(item, dict)]
    )
    structural_questions = {item.get("question_id"): item for item in structurally_valid}
    issues: list[str] = []
    if structural_issue_count:
        issues.append(f"{structural_issue_count} question record(s) failed basic question validation.")
    if len(raw_questions) != len(structural_questions):
        issues.append("One or more question records are malformed or have duplicate question text/IDs.")

    accepted: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(raw_questions):
        label = f"Question record {index + 1}"
        if not isinstance(raw, dict):
            issues.append(f"{label} is not an object.")
            continue

        question_id = raw.get("question_id")
        if not isinstance(question_id, str) or not question_id.strip():
            issues.append(f"{label} has no question_id.")
            continue
        if question_id in seen_ids:
            issues.append(f"{question_id} is duplicated.")
            continue
        seen_ids.add(question_id)

        if question_id not in structural_questions:
            issues.append(f"{question_id} failed basic question validation.")
            continue

        course_code = raw.get("course_code")
        course = verified_courses.get(course_code)
        if course is None:
            issues.append(f"{question_id} references a course without a verified detailed syllabus.")
            continue

        scheme_course = scheme_courses.get(course_code)
        if curriculum_catalog is not None and scheme_course is None:
            issues.append(f"{question_id} references a course missing from the scheme catalogue.")
            continue

        if raw.get("semester") != course.get("semester") or raw.get("semester") != question_bank.get("semester"):
            issues.append(f"{question_id} has a semester that does not match its syllabus course or question bank.")
            continue
        if raw.get("pathway_code") != course.get("pathway_code") or raw.get("pathway_code") != question_bank.get("pathway_code"):
            issues.append(f"{question_id} has a pathway that does not match its syllabus course.")
            continue
        if scheme_course is not None and (
            raw.get("semester") != scheme_course.get("semester")
            or raw.get("pathway_code") != scheme_course.get("pathway_code")
            or course.get("course_title") != scheme_course.get("course_title")
        ):
            issues.append(f"{question_id} does not match the scheme catalogue course record.")
            continue

        module = next(
            (
                item
                for item in course.get("modules", [])
                if isinstance(item, dict) and item.get("module_number") == raw.get("module_number")
            ),
            None,
        )
        if module is None:
            issues.append(f"{question_id} references a module that is not in the verified syllabus.")
            continue

        concept = raw.get("concept")
        if not isinstance(concept, str) or concept not in module.get("topics", []):
            issues.append(f"{question_id} concept does not exactly match a topic in its syllabus module.")
            continue
        if raw.get("type") not in ALLOWED_TYPES:
            issues.append(f"{question_id} has an unsupported question type.")
            continue
        if raw.get("difficulty") not in ALLOWED_DIFFICULTIES:
            issues.append(f"{question_id} has an unsupported difficulty.")
            continue
        if raw.get("editorial_status") != "DRAFT_REVIEW_REQUIRED":
            issues.append(f"{question_id} must remain marked for educator review.")
            continue
        if raw.get("content_origin") != "ORIGINAL_ECOQUIZ_PRACTICE":
            issues.append(f"{question_id} has an unrecognised content origin.")
            continue

        accepted.append(
            {
                **raw,
                "course_title": course.get("course_title"),
                "module_title": module.get("title"),
                "curriculum_code": question_bank.get("curriculum_code"),
                "question_bank_id": question_bank.get("question_bank_id"),
            }
        )

    return accepted, issues


def get_question_bank_options(
    questions: list[dict[str, Any]],
    question_bank: dict[str, Any],
) -> dict[str, Any]:
    """Summarise the course/module/concept coverage of valid mapped questions."""
    by_course: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for question in questions:
        by_course[question["course_code"]].append(question)

    syllabus_source = question_bank.get("source", {})
    courses = []
    for course_code, course_questions in sorted(by_course.items()):
        course_questions.sort(key=lambda item: (item["module_number"], item["question_id"]))
        by_module: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for question in course_questions:
            by_module[question["module_number"]].append(question)

        modules = []
        for module_number, module_questions in sorted(by_module.items()):
            concepts = Counter(question["concept"] for question in module_questions)
            modules.append(
                {
                    "module_number": module_number,
                    "module_title": module_questions[0]["module_title"],
                    "question_count": len(module_questions),
                    "concepts": [
                        {"name": name, "question_count": count}
                        for name, count in sorted(concepts.items())
                    ],
                    "available_counts": [count for count in (3, 4, 5) if len(module_questions) >= count],
                }
            )

        courses.append(
            {
                "course_code": course_code,
                "course_title": course_questions[0]["course_title"],
                "semester": course_questions[0]["semester"],
                "pathway_code": course_questions[0]["pathway_code"],
                "question_count": len(course_questions),
                "module_count": len(modules),
                "available_counts": [count for count in (3, 4, 5) if len(course_questions) >= count],
                "modules": modules,
            }
        )

    return {
        "question_bank_id": question_bank.get("question_bank_id"),
        "curriculum_code": question_bank.get("curriculum_code"),
        "semester": question_bank.get("semester"),
        "pathway_code": question_bank.get("pathway_code"),
        "question_count": len(questions),
        "course_count": len(courses),
        "editorial_review_required": True,
        "content_notice": question_bank.get("content_notice", "These practice questions require educator review."),
        "source": {
            "source_title": syllabus_source.get("source_title"),
            "source_url": syllabus_source.get("source_url"),
            "verification_status": syllabus_source.get("verification_status"),
            "retrieved_on": syllabus_source.get("retrieved_on"),
        },
        "courses": courses,
    }


def select_curriculum_questions(
    questions: list[dict[str, Any]],
    *,
    course_code: str,
    module_number: int | None = None,
    preferred_difficulty: str = "Easy",
    count: int = 3,
    rng: Any = None,
) -> list[dict[str, Any]]:
    """Select mapped questions for a course or a single module.

    Preferred-difficulty questions are selected first; other levels fill the
    remaining slots. A module currently contains three questions, so module
    quizzes are deliberately limited to three until the bank is expanded.
    """
    if preferred_difficulty not in ALLOWED_DIFFICULTIES:
        raise ValueError("Unsupported difficulty.")
    if count not in {3, 4, 5}:
        raise ValueError("Question count must be 3, 4, or 5.")

    candidates = [question for question in questions if question.get("course_code") == course_code]
    if module_number is not None:
        candidates = [question for question in candidates if question.get("module_number") == module_number]
        if count != 3:
            raise ValueError("A module-specific quiz currently supports exactly 3 questions.")

    randomizer = rng or random
    preferred = [q for q in candidates if q.get("difficulty") == preferred_difficulty]
    other = [q for q in candidates if q.get("difficulty") != preferred_difficulty]
    randomizer.shuffle(preferred)
    randomizer.shuffle(other)
    selected = preferred[:count]
    if len(selected) < count:
        selected.extend(other[: count - len(selected)])
    if len(selected) != count:
        raise ValueError(f"Only {len(candidates)} mapped questions are available for this selection.")
    return selected
