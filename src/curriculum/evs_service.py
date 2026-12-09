"""EVS-only curriculum catalogue and question-bank services.

School banks are matched to an exact board/class/session/medium catalogue.
College practice uses the existing general environmental question bank and is
explicitly not presented as university-syllabus-mapped content.
"""

from __future__ import annotations

import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from src.validator import validate_questions
from src.curriculum.evs_quality_service import audit_question_bank, get_stage_policy

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCHOOL_EVS_CATALOG_PATH = (
    PROJECT_ROOT / "data" / "curricula" / "evs" / "cbse" / "class_06_2026_27_english.json"
)
DEFAULT_SCHOOL_EVS_BANK_PATH = (
    PROJECT_ROOT / "data" / "question_banks" / "schools" / "cbse_class_06_evs_2026_27_english.json"
)
DEFAULT_COLLEGE_EVS_QUESTIONS_PATH = PROJECT_ROOT / "data" / "questions.json"
DEFAULT_COLLEGE_EVS_MANIFEST_PATH = (
    PROJECT_ROOT / "data" / "question_banks" / "college" / "general_evs_manifest.json"
)
DEFAULT_SCHOOL_EVS_REGISTRY_PATH = PROJECT_ROOT / "data" / "curricula" / "evs" / "school_evs_registry.json"

ALLOWED_TYPES = {"MCQ", "True/False", "Scenario-based"}
ALLOWED_DIFFICULTIES = {"Easy", "Medium", "Hard"}

COLLEGE_TOPIC_DESCRIPTIONS = {
    "Climate Change": "Climate drivers, mitigation, adaptation and greenhouse-gas emissions.",
    "Biodiversity": "Species diversity, habitats, ecosystem functions and conservation.",
    "Waste Management": "Waste prevention, segregation, recycling and safe handling.",
    "Pollution": "Air, water and other forms of pollution, their sources and impacts.",
    "Renewable Energy": "Renewable energy sources, energy efficiency and transition choices.",
    "Water Conservation": "Freshwater resources, water efficiency and conservation practices.",
    "Sustainable Development": "Responsible resource use and social, environmental and economic sustainability.",
}


def _load_json(path: str | Path, label: str) -> dict[str, Any]:
    file_path = Path(path)
    try:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"{label} not found: {file_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label} contains invalid JSON: {file_path}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"{label} root must be a JSON object.")
    return payload


def load_evs_catalog(path: str | Path = DEFAULT_SCHOOL_EVS_CATALOG_PATH) -> dict[str, Any]:
    """Load the school EVS topic/concept catalogue."""
    catalogue = _load_json(path, "EVS curriculum catalogue")
    if not isinstance(catalogue.get("topics"), list) or not isinstance(catalogue.get("sources"), list):
        raise ValueError("EVS catalogue must contain topics and sources arrays.")
    return catalogue


def load_school_evs_question_bank(path: str | Path = DEFAULT_SCHOOL_EVS_BANK_PATH) -> dict[str, Any]:
    """Load the exact school EVS question-bank JSON."""
    bank = _load_json(path, "School EVS question bank")
    if not isinstance(bank.get("questions"), list):
        raise ValueError("School EVS question bank must contain a questions array.")
    return bank


def load_college_evs_questions(path: str | Path = DEFAULT_COLLEGE_EVS_QUESTIONS_PATH) -> list[dict[str, Any]]:
    """Load and structurally validate the general college EVS practice bank."""
    file_path = Path(path)
    try:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"College EVS question bank not found: {file_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"College EVS question bank contains invalid JSON: {file_path}") from exc
    if not isinstance(payload, list):
        raise ValueError("College EVS question bank must contain a JSON list.")
    valid, issue_count = validate_questions([item.copy() for item in payload if isinstance(item, dict)])
    if issue_count or len(valid) != len(payload):
        raise ValueError(f"College EVS question bank contains {issue_count} invalid or duplicate question records.")
    return valid


def load_college_evs_manifest(path: str | Path = DEFAULT_COLLEGE_EVS_MANIFEST_PATH) -> dict[str, Any]:
    return _load_json(path, "College EVS question-bank manifest")


def load_school_evs_registry(path: str | Path = DEFAULT_SCHOOL_EVS_REGISTRY_PATH) -> dict[str, Any]:
    registry = _load_json(path, "School EVS catalogue registry")
    if not isinstance(registry.get("imported_catalogues"), list) or not isinstance(registry.get("pending_scopes"), list):
        raise ValueError("School EVS registry must contain imported_catalogues and pending_scopes arrays.")
    return registry


def load_school_evs_bundles(registry: dict[str, Any], project_root: str | Path = PROJECT_ROOT) -> dict[tuple[str, str, str, str], dict[str, Any]]:
    """Load exact school board/class/session/medium catalogue and bank pairs."""
    root = Path(project_root)
    bundles: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for entry in registry.get("imported_catalogues", []):
        catalogue = load_evs_catalog(root / entry["catalogue_path"])
        bank = load_school_evs_question_bank(root / entry["question_bank_path"])
        valid, issues = validate_school_evs_question_bank(bank, catalogue)
        scope = catalogue.get("curriculum", {})
        key = (
            str(scope.get("board_code", "")).upper(),
            str(scope.get("grade_code", "")).upper(),
            str(scope.get("academic_session", "")),
            str(scope.get("medium_of_instruction", "")).casefold(),
        )
        if key in bundles:
            raise ValueError(f"Duplicate school EVS catalogue registration for {key}.")
        bundles[key] = {
            "catalogue": catalogue,
            "bank": bank,
            "valid_questions": valid,
            "validation_issues": issues,
            "registry_entry": entry,
        }
    return bundles


def find_school_evs_bundle(
    bundles: dict[tuple[str, str, str, str], dict[str, Any]],
    board_code: str | None, grade_code: str | None, academic_session: str | None, medium_of_instruction: str | None,
) -> dict[str, Any] | None:
    key = (str(board_code or "").upper(), str(grade_code or "").upper(), str(academic_session or ""), str(medium_of_instruction or "").casefold())
    return bundles.get(key)


def find_school_evs_pending_scope(
    registry: dict[str, Any], board_code: str | None, grade_code: str | None, academic_session: str | None,
) -> dict[str, Any] | None:
    for item in registry.get("pending_scopes", []):
        if (str(item.get("board_code", "")).upper() == str(board_code or "").upper()
            and str(item.get("grade_code", "")).upper() == str(grade_code or "").upper()
            and item.get("academic_session") == academic_session):
            return item
    return None


def validate_school_evs_question_bank(
    bank: dict[str, Any], catalogue: dict[str, Any]
) -> tuple[list[dict[str, Any]], list[str]]:
    """Validate each school question against an exact catalogue topic/concept."""
    issues: list[str] = []
    curriculum = catalogue.get("curriculum", {})
    expected_scope = {
        "board_code": curriculum.get("board_code"),
        "grade_code": curriculum.get("grade_code"),
        "academic_session": curriculum.get("academic_session"),
        "medium_of_instruction": curriculum.get("medium_of_instruction"),
    }
    if bank.get("catalog_id") != catalogue.get("catalog_id"):
        return [], ["Question bank catalog_id does not match the loaded EVS catalogue."]
    for key, expected in expected_scope.items():
        if bank.get(key) != expected:
            issues.append(f"Question bank {key} does not match the EVS catalogue.")
    if issues:
        return [], issues

    source_ids = {row.get("source_id") for row in catalogue.get("sources", []) if isinstance(row, dict)}
    topic_map = {
        topic.get("topic_id"): topic
        for topic in catalogue.get("topics", [])
        if isinstance(topic, dict) and topic.get("topic_id")
    }
    accepted: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for idx, raw in enumerate(bank.get("questions", []), start=1):
        label = f"Question {idx}"
        if not isinstance(raw, dict):
            issues.append(f"{label} is not an object.")
            continue
        qid = raw.get("question_id")
        if not isinstance(qid, str) or not qid.strip() or qid in seen_ids:
            issues.append(f"{label} has a missing or duplicate question_id.")
            continue
        seen_ids.add(qid)
        topic = topic_map.get(raw.get("topic_id"))
        if topic is None:
            issues.append(f"{qid} references a topic that is not in the EVS catalogue.")
            continue
        if raw.get("topic") != topic.get("topic_name"):
            issues.append(f"{qid} topic label does not match its catalogue topic.")
            continue
        if raw.get("chapter_id") != topic.get("chapter_id") or raw.get("chapter_title") != topic.get("chapter_title"):
            issues.append(f"{qid} chapter mapping does not match the catalogue topic.")
            continue
        concepts = {c.get("concept_id"): c.get("concept_name") for c in topic.get("concepts", []) if isinstance(c, dict)}
        if raw.get("concept_id") not in concepts or raw.get("concept") != concepts.get(raw.get("concept_id")):
            issues.append(f"{qid} concept mapping does not match the catalogue topic.")
            continue
        if raw.get("type") not in ALLOWED_TYPES or raw.get("difficulty") not in ALLOWED_DIFFICULTIES:
            issues.append(f"{qid} has an unsupported question type or difficulty.")
            continue
        if not isinstance(raw.get("question"), str) or not raw["question"].strip():
            issues.append(f"{qid} has no question text.")
            continue
        options = raw.get("options")
        if raw.get("type") == "True/False":
            if options not in ([], None) or raw.get("answer") not in {"True", "False"}:
                issues.append(f"{qid} has invalid True/False options or answer.")
                continue
        else:
            if not isinstance(options, list) or len(options) < 2 or raw.get("answer") not in options:
                issues.append(f"{qid} has invalid answer options.")
                continue
        question_sources = raw.get("source_ids")
        if not isinstance(question_sources, list) or not question_sources or not set(question_sources).issubset(source_ids):
            issues.append(f"{qid} has missing or unknown source_ids.")
            continue
        if raw.get("editorial_status") != "DRAFT_REVIEW_REQUIRED":
            issues.append(f"{qid} must remain marked DRAFT_REVIEW_REQUIRED.")
            continue
        if raw.get("content_origin") != "ORIGINAL_ECOQUIZ_PRACTICE":
            issues.append(f"{qid} has an unrecognised content origin.")
            continue
        accepted.append(raw.copy())

    return accepted, issues


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")


def get_school_evs_options(
    catalogue: dict[str, Any], bank: dict[str, Any], questions: list[dict[str, Any]],
    validation_issues: list[str] | None = None,
    *, learner_stage: str | None = None,
) -> dict[str, Any]:
    """Build the school EVS UI options and topic counts."""
    question_counts = Counter(item.get("topic_id") for item in questions)
    topics = []
    topic_format_counts: dict[str, dict[str, int]] = {}
    for topic in catalogue.get("topics", []):
        topic_id = topic.get("topic_id")
        count = question_counts.get(topic_id, 0)
        topics.append(
            {
                **topic,
                "question_count": count,
                "question_types": ["Mixed"] if count >= 3 else [],
            }
        )
        topic_format_counts[topic_id] = {"Mixed": count}
    curriculum = catalogue.get("curriculum", {})
    stage = learner_stage or bank.get("target_learner_stage")
    stage_policy = get_stage_policy(stage) if stage else None
    quality_report = audit_question_bank(questions, catalogue=catalogue)
    return {
        "available": bool(questions) and not validation_issues and quality_report["automated_issue_count"] == 0,
        "bank_id": bank.get("question_bank_id"),
        "bank_type": "SCHOOL_CURRICULUM_ALIGNED_EVS_PRACTICE",
        "education_system": "SCHOOL",
        "profile_scope": {
            "board_code": curriculum.get("board_code"),
            "grade_code": curriculum.get("grade_code"),
            "academic_session": curriculum.get("academic_session"),
            "medium_of_instruction": curriculum.get("medium_of_instruction"),
        },
        "catalog_id": catalogue.get("catalog_id"),
        "catalogue_status": catalogue.get("catalogue_status"),
        "scope_notice": catalogue.get("scope_notice"),
        "learning_area": curriculum.get("learning_area"),
        "curriculum_position": curriculum.get("curriculum_position"),
        "learner_stage": stage,
        "difficulty_guidance": stage_policy,
        "quality_report": quality_report,
        "topics": topics,
        "question_types": ["Mixed"],
        "difficulties": (stage_policy.get("allowed_difficulties", ["Easy", "Medium"]) if stage_policy else ["Easy", "Medium"]),
        "question_counts": [count for count in (3, 4, 5) if any(topic_format_counts[t].get("Mixed", 0) >= count for t in topic_format_counts)],
        "topic_format_counts": topic_format_counts,
        "question_count": len(questions),
        "editorial_review_required": True,
        "content_note": bank.get("content_notice", "School EVS questions require educator review."),
        "sources": catalogue.get("sources", []),
        "validation_issues": list(validation_issues or []),
    }


def get_college_evs_options(
    questions: list[dict[str, Any]], manifest: dict[str, Any],
    *, semester: int | None = None, environmental_courses: list[dict[str, Any]] | None = None,
    learner_stage: str = "COLLEGE",
) -> dict[str, Any]:
    """Build general college EVS options; never claim university syllabus mapping."""
    topic_items: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for question in questions:
        topic = str(question.get("topic", "Environmental Studies"))
        topic_items[topic].append(question)

    topics = []
    topic_format_counts: dict[str, dict[str, int]] = {}
    for topic_name, rows in sorted(topic_items.items()):
        topic_id = _slug(topic_name)
        type_counts = Counter(row.get("type") for row in rows)
        topics.append(
            {
                "topic_id": topic_id,
                "topic_name": topic_name,
                "topic_description": COLLEGE_TOPIC_DESCRIPTIONS.get(topic_name, "General environmental studies practice."),
                "chapter_title": None,
                "concepts": [{"concept_id": topic_id, "concept_name": topic_name}],
                "question_count": len(rows),
                "question_types": [item for item in sorted(ALLOWED_TYPES) if type_counts.get(item, 0) >= 3],
            }
        )
        topic_format_counts[topic_id] = {kind: type_counts.get(kind, 0) for kind in ALLOWED_TYPES}

    quality_report = audit_question_bank(questions)
    stage_policy = get_stage_policy(learner_stage)
    return {
        "available": bool(questions) and quality_report["automated_issue_count"] == 0,
        "bank_id": manifest.get("question_bank_id"),
        "bank_type": manifest.get("bank_type"),
        "education_system": "UNIVERSITY",
        "profile_scope": {"semester": semester},
        "learner_stage": learner_stage,
        "difficulty_guidance": stage_policy,
        "quality_report": quality_report,
        "curriculum_alignment": manifest.get("curriculum_alignment"),
        "topics": topics,
        "question_types": ["MCQ", "True/False", "Scenario-based"],
        "difficulties": ["Easy", "Medium", "Hard"],
        "question_counts": [3, 4, 5],
        "topic_format_counts": topic_format_counts,
        "question_count": len(questions),
        "editorial_review_required": manifest.get("editorial_status") != "APPROVED",
        "content_note": manifest.get("content_notice"),
        "environmental_courses": environmental_courses or [],
    }


def select_evs_questions(
    questions: list[dict[str, Any]], *, topic_id: str,
    preferred_difficulty: str = "Easy", count: int = 3,
    question_type: str = "Mixed", rng: Any = None, learner_stage: str | None = None,
) -> list[dict[str, Any]]:
    """Select a question set from one EVS topic, preferring requested difficulty."""
    if count not in {3, 4, 5}:
        raise ValueError("Question count must be 3, 4, or 5.")
    if preferred_difficulty not in ALLOWED_DIFFICULTIES:
        raise ValueError("Choose a valid difficulty.")
    randomizer = rng or random
    topic_questions = [item.copy() for item in questions if item.get("topic_id") == topic_id]
    if learner_stage:
        stage_policy = get_stage_policy(learner_stage)
        allowed = set(stage_policy["allowed_difficulties"])
        if preferred_difficulty not in allowed:
            raise ValueError(f"{stage_policy['label']} practice supports these difficulty levels: {', '.join(stage_policy['allowed_difficulties'])}.")
        topic_questions = [item for item in topic_questions if item.get("difficulty") in allowed]
    if question_type != "Mixed":
        topic_questions = [item for item in topic_questions if item.get("type") == question_type]
    preferred = [item for item in topic_questions if item.get("difficulty") == preferred_difficulty]
    other = [item for item in topic_questions if item.get("difficulty") != preferred_difficulty]
    randomizer.shuffle(preferred)
    randomizer.shuffle(other)
    selected = preferred[:count]
    if len(selected) < count:
        selected.extend(other[: count - len(selected)])
    if len(selected) < count:
        raise ValueError(f"Only {len(selected)} questions are available for the selected EVS topic, learner stage and format.")
    return selected


def find_environmental_courses(catalogue: dict[str, Any], semester: int, pathway_code: str) -> list[dict[str, Any]]:
    """Return only course records whose titles clearly identify an environmental area."""
    allowed = {pathway_code}
    if pathway_code in {"A", "B"}:
        allowed.add("COMMON")
    terms = ("environment", "ecology", "sustainab", "conservation")
    matches = []
    for course in catalogue.get("courses", []):
        if not isinstance(course, dict) or course.get("semester") != semester or course.get("pathway_code") not in allowed:
            continue
        title = str(course.get("course_title", "")).casefold()
        if any(term in title for term in terms):
            matches.append({
                "course_code": course.get("course_code"),
                "course_title": course.get("course_title"),
                "semester": course.get("semester"),
                "pathway_code": course.get("pathway_code"),
                "course_category": course.get("course_category"),
                "detailed_syllabus_status": "NOT_IMPORTED",
                "note": "The course-level record exists, but a verified detailed EVS syllabus and course-specific question mapping have not been imported.",
            })
    return matches
