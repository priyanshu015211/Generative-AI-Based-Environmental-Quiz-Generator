"""JSON-backed detailed syllabus lookup and course-list annotations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_SYLLABUS_PATH = (
    Path(__file__).resolve().parents[2]
    / "legacy"
    / "retired_syllabi"
    / "college"
    / "vtu"
    / "be_aiml_2025_semester_4.json"
)


def load_syllabus_catalog(path: str | Path = DEFAULT_SYLLABUS_PATH) -> dict[str, Any]:
    """Load the detailed syllabus catalogue from JSON."""
    source_path = Path(path)
    try:
        with source_path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Detailed syllabus catalogue not found: {source_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Detailed syllabus catalogue contains invalid JSON: {source_path}") from exc

    if not isinstance(payload, dict):
        raise ValueError("Detailed syllabus catalogue root must be a JSON object.")
    if not isinstance(payload.get("courses"), list):
        raise ValueError("Detailed syllabus catalogue must include a courses array.")
    return payload


def get_course_syllabus(
    syllabus_catalog: dict[str, Any], course_code: str
) -> dict[str, Any] | None:
    """Return only verified detailed syllabus records for the requested course."""
    for course in syllabus_catalog.get("courses", []):
        if (
            isinstance(course, dict)
            and course.get("course_code") == course_code
            and course.get("verification_status") == "VERIFIED"
            and isinstance(course.get("modules"), list)
            and len(course.get("modules", [])) > 0
        ):
            return course.copy()
    return None


def get_withheld_course_reason(
    syllabus_catalog: dict[str, Any], course_code: str
) -> str | None:
    """Explain why a course's detailed syllabus has intentionally been withheld."""
    for course in syllabus_catalog.get("withheld_course_records", []):
        if isinstance(course, dict) and course.get("course_code") == course_code:
            return str(course.get("reason") or "Detailed syllabus is pending verification.")
    return None


def annotate_courses_with_syllabus(
    courses: list[dict[str, Any]], syllabus_catalog: dict[str, Any]
) -> list[dict[str, Any]]:
    """Attach module availability without changing the source course records."""
    annotated: list[dict[str, Any]] = []
    for course in courses:
        item = course.copy()
        code = item.get("course_code")
        if not code:
            item.update(
                syllabus_status="NOT_APPLICABLE",
                syllabus_module_count=0,
                syllabus_note="This is a selection slot, not a fixed course record.",
            )
        else:
            syllabus = get_course_syllabus(syllabus_catalog, str(code))
            if syllabus:
                item.update(
                    syllabus_status="AVAILABLE",
                    syllabus_module_count=len(syllabus.get("modules", [])),
                    syllabus_note="Verified detailed module data is available.",
                )
            else:
                withheld_reason = get_withheld_course_reason(syllabus_catalog, str(code))
                item.update(
                    syllabus_status="PENDING_REVIEW" if withheld_reason else "NOT_IMPORTED",
                    syllabus_module_count=0,
                    syllabus_note=withheld_reason or "Detailed module data has not been imported for this course yet.",
                )
        annotated.append(item)
    return annotated
