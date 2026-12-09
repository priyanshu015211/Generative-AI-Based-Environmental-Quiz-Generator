"""JSON-backed school education profile options and validation."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

DEFAULT_SCHOOL_BOARDS_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "curricula"
    / "schools"
    / "board_catalog.json"
)

STREAM_CODES = {"SCIENCE", "COMMERCE", "HUMANITIES", "VOCATIONAL", "NOT_SPECIFIED"}


def load_school_board_catalog(path: str | Path = DEFAULT_SCHOOL_BOARDS_PATH) -> dict[str, Any]:
    """Load board/profile options; this catalogue is not a subject syllabus."""
    catalog_path = Path(path)
    try:
        with catalog_path.open("r", encoding="utf-8") as file:
            catalog = json.load(file)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"School board catalogue not found: {catalog_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"School board catalogue contains invalid JSON: {catalog_path}") from exc

    if not isinstance(catalog, dict) or not isinstance(catalog.get("boards"), list):
        raise ValueError("School board catalogue must contain a boards array.")
    return catalog


def get_school_profile_options(catalog: dict[str, Any]) -> dict[str, Any]:
    """Return safe profile options without implying that syllabi are imported."""
    boards = []
    for board in catalog.get("boards", []):
        if not isinstance(board, dict):
            continue
        boards.append(
            {
                "board_code": board.get("board_code"),
                "board_name": board.get("board_name"),
                "short_name": board.get("short_name"),
                "authority": board.get("authority"),
                "source_urls": list(board.get("source_urls", [])),
                "source_note": board.get("source_note", ""),
                "sources_retrieved_on": board.get("sources_retrieved_on"),
                "profile_options_status": board.get("profile_options_status", "SOURCE_REFERENCES_CHECKED"),
                "levels": [dict(level) for level in board.get("levels", []) if isinstance(level, dict)],
                "stream_options": [
                    dict(stream) for stream in catalog.get("stream_options", [])
                    if isinstance(stream, dict)
                ],
                "subject_catalogue_status": "NOT_IMPORTED",
            }
        )
    return {
        "catalog_schema_version": catalog.get("catalog_schema_version"),
        "default_academic_session": catalog.get("default_academic_session", "2026-27"),
        "scope_note": catalog.get("scope_note", ""),
        "boards": boards,
    }


def build_school_student_profile(
    catalog: dict[str, Any],
    *,
    board_code: str,
    grade_code: str,
    academic_session: str = "2026-27",
    medium_of_instruction: str = "English",
    study_stream: str | None = None,
    student_name: str = "",
    institution_name: str = "",
) -> tuple[dict[str, Any] | None, list[str]]:
    """Validate a school pathway and create a profile-only record.

    Subject/chapter availability remains NOT_IMPORTED until authoritative
    class- and board-specific syllabus records are added and verified.
    """
    errors: list[str] = []
    board = next(
        (item for item in catalog.get("boards", []) if isinstance(item, dict) and item.get("board_code") == board_code),
        None,
    )
    if board is None:
        return None, ["Select a supported school board."]

    level = next(
        (item for item in board.get("levels", []) if isinstance(item, dict) and item.get("grade_code") == grade_code),
        None,
    )
    if level is None:
        return None, ["The selected class or PUC year is not available for this board."]

    session = academic_session.strip()
    session_match = re.fullmatch(r"(20\d{2})-(\d{2})", session)
    if not session_match or int(session_match.group(2)) != (int(session_match.group(1)) + 1) % 100:
        errors.append("Enter a consecutive academic session in YYYY-YY format, for example 2026-27.")

    medium = medium_of_instruction.strip()
    if not medium:
        errors.append("Enter the medium of instruction.")
    elif len(medium) > 60:
        errors.append("Medium of instruction must be 60 characters or fewer.")

    selected_stream = (study_stream or "").strip().upper() or None
    if level.get("grade_number", 0) < 11 and selected_stream:
        errors.append("A study stream can only be selected for Classes 11–12 or PUC I–II.")
    elif selected_stream and selected_stream not in STREAM_CODES:
        errors.append("Select a valid study stream.")

    name = student_name.strip()
    institution = institution_name.strip()
    if len(name) > 100:
        errors.append("Student name must be 100 characters or fewer.")
    if len(institution) > 180:
        errors.append("Institution name must be 180 characters or fewer.")

    if errors:
        return None, errors

    grade_number = int(level["grade_number"])
    stream_label = None
    if selected_stream:
        stream_label = next(
            (item.get("label") for item in catalog.get("stream_options", []) if item.get("code") == selected_stream),
            selected_stream.replace("_", " ").title(),
        )

    # Stream labels are broad profile descriptors only; actual subject
    # combinations depend on each school's approved offering and will be
    # imported from verified catalogue records later.
    pathway_label = level.get("stage_label", level.get("stage_code", "School"))
    profile = {
        "profile_schema_version": 2,
        "education_level": "SCHOOL",
        "education_system": "SCHOOL",
        "student_name": name,
        "institution_name": institution,
        "authority": board.get("authority"),
        "board_code": board_code,
        "board_name": board.get("board_name"),
        "board_short_name": board.get("short_name"),
        "program_name": board.get("short_name"),
        "grade_code": grade_code,
        "grade_number": grade_number,
        "level_label": level.get("level_label"),
        "stage_code": level.get("stage_code"),
        "stage_label": level.get("stage_label"),
        "pathway_code": level.get("stage_code"),
        "pathway_name": pathway_label,
        "academic_session": session,
        "medium_of_instruction": medium,
        "study_stream": selected_stream,
        "study_stream_label": stream_label,
        "curriculum_code": f"{board_code}-{session}-{grade_code}",
        "curriculum_status": "PROFILE_ONLY",
        "subject_catalogue_status": "NOT_IMPORTED",
        "subject_count": 0,
        "course_count": 0,
        "source_urls": list(board.get("source_urls", [])),
        "source_note": board.get("source_note", ""),
        "verification_status": "SOURCE_LINKED_NOT_IMPORTED",
        "sources_retrieved_on": board.get("sources_retrieved_on"),
    }
    return profile, []
