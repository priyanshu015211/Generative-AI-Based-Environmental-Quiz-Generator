"""JSON-backed academic profile operations.

The service intentionally has no database dependency. It reads verified
curriculum catalogue JSON and builds a normalized profile object for the
application layer. The current React client stores the profile locally in
the browser until persistent storage is introduced later.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_CATALOG_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "curricula"
    / "college"
    / "vtu"
    / "be_aiml_2025.json"
)


def load_curriculum_catalog(path: str | Path = DEFAULT_CATALOG_PATH) -> dict[str, Any]:
    """Load a curriculum catalogue from a UTF-8 JSON file."""
    catalog_path = Path(path)
    try:
        with catalog_path.open("r", encoding="utf-8") as file:
            catalog = json.load(file)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Curriculum catalogue not found: {catalog_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Curriculum catalogue contains invalid JSON: {catalog_path}") from exc

    if not isinstance(catalog, dict):
        raise ValueError("Curriculum catalogue root must be a JSON object.")
    return catalog


def get_available_semesters(catalog: dict[str, Any]) -> list[int]:
    """Return the semester numbers declared by the catalogue, in order."""
    levels = catalog.get("academic_levels", [])
    semesters = {
        level.get("level_number")
        for level in levels
        if isinstance(level, dict)
        and level.get("level_type") == "SEMESTER"
        and isinstance(level.get("level_number"), int)
        and not isinstance(level.get("level_number"), bool)
    }
    return sorted(semesters)


def get_pathway_options_for_semester(
    catalog: dict[str, Any], semester: int
) -> list[dict[str, str]]:
    """Return relevant pathway choices for a semester.

    Earlier semesters in the current catalogue use COMMON. Semesters VII and
    VIII expose the separately defined Scheme A and Scheme B pathways.
    """
    available = get_available_semesters(catalog)
    if semester not in available:
        return []

    pathway_rows = catalog.get("pathways", [])
    if semester in (7, 8):
        relevant_codes = {"A", "B"}
    else:
        relevant_codes = {"COMMON"}

    return [
        {
            "pathway_code": row["pathway_code"],
            "pathway_name": row.get("pathway_name", row["pathway_code"]),
        }
        for row in pathway_rows
        if isinstance(row, dict) and row.get("pathway_code") in relevant_codes
    ]


def get_courses_for_profile(
    catalog: dict[str, Any], semester: int, pathway_code: str
) -> list[dict[str, Any]]:
    """Return catalogue courses that apply to a selected semester/pathway."""
    if semester not in get_available_semesters(catalog):
        return []

    allowed_pathways = {pathway_code}
    if pathway_code in {"A", "B"}:
        # Include any course explicitly marked common if a later catalogue
        # version uses common courses alongside a final-year pathway.
        allowed_pathways.add("COMMON")

    courses = [
        course.copy()
        for course in catalog.get("courses", [])
        if isinstance(course, dict)
        and course.get("semester") == semester
        and course.get("pathway_code") in allowed_pathways
    ]
    return sorted(
        courses,
        key=lambda course: (
            str(course.get("course_code") or course.get("slot_identifier") or ""),
            str(course.get("course_title") or ""),
        ),
    )


def build_student_profile(
    catalog: dict[str, Any],
    semester: int,
    pathway_code: str | None = None,
    student_name: str = "",
    institution_name: str = "",
) -> tuple[dict[str, Any] | None, list[str]]:
    """Validate selections and create a normalized student profile.

    Returns ``(profile, [])`` on success or ``(None, errors)`` on failure.
    The profile intentionally contains catalogue identifiers and source
    provenance so downstream modules can use the same curriculum version.
    """
    errors: list[str] = []
    available_semesters = get_available_semesters(catalog)

    if isinstance(semester, bool) or not isinstance(semester, int):
        errors.append("Select a valid semester.")
    elif semester not in available_semesters:
        errors.append(
            "The selected semester is not currently available in the verified curriculum catalogue."
        )

    if errors:
        return None, errors

    if semester in (7, 8):
        if pathway_code not in {"A", "B"}:
            errors.append("Choose Scheme A or Scheme B for Semester VII or VIII.")
    elif pathway_code not in (None, "COMMON"):
        errors.append("Semesters III–VI use the common curriculum pathway.")

    pathway_options = get_pathway_options_for_semester(catalog, semester)
    pathway_lookup = {item["pathway_code"]: item["pathway_name"] for item in pathway_options}
    selected_pathway = pathway_code or "COMMON"
    if selected_pathway not in pathway_lookup:
        errors.append("The selected pathway is not available for this semester.")

    courses = get_courses_for_profile(catalog, semester, selected_pathway)
    if not courses:
        errors.append("No course records are available for this semester and pathway.")

    program = catalog.get("program", {})
    curriculum = catalog.get("curriculum", {})
    source = catalog.get("source", {})
    if not isinstance(program, dict) or not isinstance(curriculum, dict) or not isinstance(source, dict):
        errors.append("The curriculum catalogue is missing required programme or source metadata.")

    if errors:
        return None, errors

    semester_record = next(
        level
        for level in catalog.get("academic_levels", [])
        if level.get("level_number") == semester and level.get("level_type") == "SEMESTER"
    )

    profile = {
        "profile_schema_version": 1,
        "student_name": student_name.strip(),
        "institution_name": institution_name.strip(),
        "education_level": program.get("program_type"),
        "education_system": "UNIVERSITY",
        "authority": source.get("authority"),
        "qualification_code": program.get("qualification_code"),
        "degree_name": program.get("degree_name"),
        "program_code": program.get("program_code"),
        "program_name": program.get("program_name"),
        "branch_name": program.get("branch_name"),
        "curriculum_code": curriculum.get("curriculum_code"),
        "curriculum_name": curriculum.get("curriculum_name"),
        "scheme_code": curriculum.get("scheme_code"),
        "scheme_name": curriculum.get("scheme_name"),
        "academic_year": curriculum.get("academic_year"),
        "semester": semester,
        "semester_label": semester_record.get("level_label", f"Semester {semester}"),
        "pathway_code": selected_pathway,
        "pathway_name": pathway_lookup[selected_pathway],
        "course_count": len(courses),
        "source_url": source.get("source_url"),
        "catalogue_url": source.get("catalogue_url"),
        "verification_status": curriculum.get("verification_status"),
    }
    return profile, []
