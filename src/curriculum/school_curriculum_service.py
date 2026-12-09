"""JSON-backed, source-linked school curriculum catalogue services."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_CBSE_CLASS6_CURRICULUM_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "curricula"
    / "schools"
    / "cbse"
    / "class_06_2026_27_english.json"
)


def load_school_curriculum_catalog(
    path: str | Path = DEFAULT_CBSE_CLASS6_CURRICULUM_PATH,
) -> dict[str, Any]:
    """Load and structurally validate a school curriculum JSON catalogue."""
    catalogue_path = Path(path)
    try:
        with catalogue_path.open("r", encoding="utf-8") as file:
            catalogue = json.load(file)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"School curriculum catalogue not found: {catalogue_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"School curriculum catalogue contains invalid JSON: {catalogue_path}") from exc

    issues = validate_school_curriculum_catalog(catalogue)
    if issues:
        raise ValueError("Invalid school curriculum catalogue: " + "; ".join(issues))
    return catalogue


def validate_school_curriculum_catalog(catalogue: Any) -> list[str]:
    """Return deterministic structural and source-reference validation issues."""
    issues: list[str] = []
    if not isinstance(catalogue, dict):
        return ["Catalogue root must be an object."]

    curriculum = catalogue.get("curriculum")
    if not isinstance(curriculum, dict):
        issues.append("Catalogue must contain a curriculum object.")
        curriculum = {}

    for field in ("catalog_id", "catalogue_status", "retrieved_on"):
        if not catalogue.get(field):
            issues.append(f"Catalogue field {field!r} is required.")
    for field in ("board_code", "grade_code", "academic_session", "medium_of_instruction"):
        if not curriculum.get(field):
            issues.append(f"Curriculum field {field!r} is required.")

    sources = catalogue.get("sources")
    if not isinstance(sources, list) or not sources:
        issues.append("Catalogue must contain a non-empty sources array.")
        sources = []
    source_ids: set[str] = set()
    for index, source in enumerate(sources):
        if not isinstance(source, dict):
            issues.append(f"Source at index {index} must be an object.")
            continue
        source_id = source.get("source_id")
        if not source_id:
            issues.append(f"Source at index {index} is missing source_id.")
            continue
        if source_id in source_ids:
            issues.append(f"Duplicate source_id {source_id!r}.")
        source_ids.add(source_id)
        if not source.get("source_url"):
            issues.append(f"Source {source_id!r} is missing source_url.")

    subjects = catalogue.get("subjects")
    if not isinstance(subjects, list) or not subjects:
        issues.append("Catalogue must contain a non-empty subjects array.")
        subjects = []

    subject_codes: set[str] = set()
    for subject_index, subject in enumerate(subjects):
        if not isinstance(subject, dict):
            issues.append(f"Subject at index {subject_index} must be an object.")
            continue
        code = subject.get("subject_code")
        if not code:
            issues.append(f"Subject at index {subject_index} is missing subject_code.")
        elif code in subject_codes:
            issues.append(f"Duplicate subject_code {code!r}.")
        else:
            subject_codes.add(code)
        if not subject.get("subject_name") or not subject.get("textbook_title"):
            issues.append(f"Subject {code or subject_index!r} needs subject_name and textbook_title.")

        for source_id in subject.get("source_ids", []):
            if source_id not in source_ids:
                issues.append(f"Subject {code!r} references unknown source_id {source_id!r}.")
        for activity in subject.get("supplementary_learning_activity_references", []):
            if not isinstance(activity, dict) or activity.get("source_id") not in source_ids:
                issues.append(f"Subject {code!r} has a supplementary activity with an unknown source.")

        chapters = subject.get("chapters", [])
        if not isinstance(chapters, list):
            issues.append(f"Subject {code!r} chapters must be an array.")
            continue
        chapter_numbers: set[int] = set()
        for chapter_index, chapter in enumerate(chapters):
            if not isinstance(chapter, dict):
                issues.append(f"Subject {code!r} chapter at index {chapter_index} must be an object.")
                continue
            number = chapter.get("chapter_number")
            if not isinstance(number, int) or number < 1:
                issues.append(f"Subject {code!r} has an invalid chapter_number at index {chapter_index}.")
            elif number in chapter_numbers:
                issues.append(f"Subject {code!r} has duplicate chapter_number {number}.")
            else:
                chapter_numbers.add(number)
            if not chapter.get("chapter_title"):
                issues.append(f"Subject {code!r} chapter {number!r} is missing chapter_title.")
            for activity in chapter.get("learning_activity_references", []):
                if not isinstance(activity, dict):
                    issues.append(f"Subject {code!r} chapter {number!r} has a malformed activity reference.")
                    continue
                if activity.get("source_id") not in source_ids:
                    issues.append(
                        f"Subject {code!r} chapter {number!r} activity references an unknown source."
                    )

    for framework in catalogue.get("cross_curricular_frameworks", []):
        if not isinstance(framework, dict):
            issues.append("Cross-curricular framework entry must be an object.")
            continue
        for source_id in framework.get("source_ids", []):
            if source_id not in source_ids:
                issues.append(f"Framework references unknown source_id {source_id!r}.")

    for language in catalogue.get("language_textbook_references", []):
        if not isinstance(language, dict):
            issues.append("Language textbook reference must be an object.")
            continue
        for source_id in language.get("source_ids", []):
            if source_id not in source_ids:
                issues.append(f"Language textbook reference uses unknown source_id {source_id!r}.")

    language_policy = catalogue.get("language_policy", {})
    if isinstance(language_policy, dict):
        for source_id in language_policy.get("source_ids", []):
            if source_id not in source_ids:
                issues.append(f"Language policy references unknown source_id {source_id!r}.")
        if language_policy.get("r3_language_selection") == "SCHOOL_SELECTED" and language_policy.get("student_language_selection_recorded") is not None:
            issues.append("A school-selected R3 policy must not preselect a student language in the shared catalogue.")

    return issues


def get_school_curriculum_catalog(
    catalogue: dict[str, Any],
    *,
    board_code: str,
    grade_code: str,
    academic_session: str,
    medium_of_instruction: str,
) -> dict[str, Any] | None:
    """Return a catalogue only for an exact supported board/class/session/medium."""
    curriculum = catalogue.get("curriculum", {})
    requested_medium = medium_of_instruction.strip().casefold()
    catalogue_medium = str(curriculum.get("medium_of_instruction", "")).strip().casefold()
    exact_match = (
        curriculum.get("board_code") == board_code.strip().upper()
        and curriculum.get("grade_code") == grade_code.strip().upper()
        and curriculum.get("academic_session") == academic_session.strip()
        and catalogue_medium == requested_medium
    )
    if not exact_match:
        return None

    # JSON data is treated as immutable at runtime; return a defensive copy for API callers.
    return json.loads(json.dumps(catalogue, ensure_ascii=False))


def summarise_school_curriculum(catalogue: dict[str, Any]) -> dict[str, Any]:
    """Build a compact profile/API coverage summary from the loaded catalogue."""
    subjects = catalogue.get("subjects", [])
    chapter_count = sum(len(item.get("chapters", [])) for item in subjects if isinstance(item, dict))
    framework_count = len(catalogue.get("cross_curricular_frameworks", []))
    return {
        "status": catalogue.get("catalogue_status", "PARTIALLY_IMPORTED"),
        "catalog_id": catalogue.get("catalog_id"),
        "subject_count": len(subjects),
        "chapter_count": chapter_count,
        "framework_count": framework_count,
        "language_textbook_option_count": len(catalogue.get("language_textbook_references", [])),
        "question_bank_status": catalogue.get("question_bank_status", "NOT_IMPORTED"),
        "message": "A partial, source-linked curriculum reference catalogue is available. Some subject chapter indexes and school-specific language choices still need verification.",
    }
