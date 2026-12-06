"""Structural validation for imported curriculum catalog JSON files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REQUIRED_SOURCE_FIELDS = (
    "authority",
    "source_title",
    "source_url",
    "catalogue_url",
    "retrieved_on",
    "verification_status",
)
REQUIRED_COURSE_FIELDS = (
    "semester",
    "pathway_code",
    "course_category",
    "course_title",
    "is_selection_slot",
    "slot_identifier",
)
SUPPORTED_VERIFICATION_STATUSES = {"DRAFT", "NEEDS_REVIEW", "VERIFIED", "RETIRED"}


def validate_catalog(catalog: dict[str, Any]) -> list[str]:
    """Return structural validation errors for a curriculum catalog.

    An empty list means the JSON is internally consistent. This function does not
    independently verify external source authenticity or academic correctness.
    Those checks require review against the cited official curriculum documents.
    """
    errors: list[str] = []
    if not isinstance(catalog, dict):
        return ["Catalog root must be a JSON object."]

    if not catalog.get("catalog_schema_version"):
        errors.append("Catalog is missing 'catalog_schema_version'.")

    source = catalog.get("source")
    if not isinstance(source, dict):
        errors.append("Missing source metadata object.")
        source = {}
    for field in REQUIRED_SOURCE_FIELDS:
        if not source.get(field):
            errors.append(f"Source metadata is missing '{field}'.")
    if source.get("verification_status") not in SUPPORTED_VERIFICATION_STATUSES:
        errors.append("Source verification_status is not a supported status.")

    program = catalog.get("program")
    if not isinstance(program, dict):
        errors.append("Missing program metadata object.")
        program = {}
    for field in ("program_code", "program_name", "program_type", "qualification_code", "branch_name"):
        if not program.get(field):
            errors.append(f"Program metadata is missing '{field}'.")

    curriculum = catalog.get("curriculum")
    if not isinstance(curriculum, dict):
        errors.append("Missing curriculum metadata object.")
        curriculum = {}
    for field in ("curriculum_code", "scheme_code", "academic_year", "verification_status"):
        if not curriculum.get(field):
            errors.append(f"Curriculum metadata is missing '{field}'.")
    if curriculum.get("verification_status") not in SUPPORTED_VERIFICATION_STATUSES:
        errors.append("Curriculum verification_status is not a supported status.")

    raw_pathways = catalog.get("pathways")
    if not isinstance(raw_pathways, list) or not raw_pathways:
        errors.append("At least one pathway must be declared.")
        raw_pathways = []
    pathway_codes: set[str] = set()
    for index, item in enumerate(raw_pathways):
        if not isinstance(item, dict) or not item.get("pathway_code"):
            errors.append(f"Pathway at index {index} has no pathway_code.")
            continue
        code = item["pathway_code"]
        if code in pathway_codes:
            errors.append(f"Duplicate pathway_code '{code}'.")
        pathway_codes.add(code)

    raw_levels = catalog.get("academic_levels")
    if not isinstance(raw_levels, list) or not raw_levels:
        errors.append("At least one academic level must be declared.")
        raw_levels = []
    levels: set[int] = set()
    for index, item in enumerate(raw_levels):
        if not isinstance(item, dict):
            errors.append(f"Academic level at index {index} must be an object.")
            continue
        number = item.get("level_number")
        if not isinstance(number, int):
            errors.append(f"Academic level at index {index} has an invalid level_number.")
        elif number in levels:
            errors.append(f"Duplicate academic level number '{number}'.")
        else:
            levels.add(number)

    courses = catalog.get("courses")
    if not isinstance(courses, list) or not courses:
        errors.append("Catalog must contain a non-empty courses list.")
        courses = []

    course_keys: set[tuple[int, str, str]] = set()
    slot_keys: set[tuple[int, str, str]] = set()
    slots_by_key: dict[tuple[int, str, str], dict[str, Any]] = {}
    for index, course in enumerate(courses):
        if not isinstance(course, dict):
            errors.append(f"Course at index {index} must be an object.")
            continue
        for field in REQUIRED_COURSE_FIELDS:
            if field not in course or course[field] is None or course[field] == "":
                errors.append(f"Course at index {index} is missing '{field}'.")
        semester = course.get("semester")
        pathway = course.get("pathway_code")
        code = course.get("course_code")
        title = course.get("course_title")
        slot_identifier = course.get("slot_identifier")

        if not isinstance(semester, int) or semester not in levels:
            errors.append(f"Course at index {index} references an undeclared semester.")
            continue
        if pathway not in pathway_codes:
            errors.append(f"Course at index {index} references undeclared pathway '{pathway}'.")
        if not isinstance(title, str) or not title.strip():
            errors.append(f"Course at index {index} has an empty course_title.")
        if not isinstance(course.get("is_selection_slot"), bool):
            errors.append(f"Course at index {index} has a non-boolean is_selection_slot value.")
        for numeric_field in (
            "assessment_duration_hours", "cie_marks", "see_marks", "total_marks", "credit_points"
        ):
            numeric_value = course.get(numeric_field)
            if numeric_value is not None and (
                isinstance(numeric_value, bool)
                or not isinstance(numeric_value, (int, float))
                or numeric_value < 0
            ):
                errors.append(f"Course at index {index} has an invalid {numeric_field} value.")
        cie = course.get("cie_marks")
        see = course.get("see_marks")
        total = course.get("total_marks")
        if isinstance(cie, (int, float)) and isinstance(see, (int, float)) and isinstance(total, (int, float)):
            if abs((cie + see) - total) > 0.01:
                errors.append(f"Course at index {index} has marks that do not add up to total_marks.")
        if not isinstance(slot_identifier, str) or not slot_identifier.strip():
            errors.append(f"Course at index {index} has an invalid slot_identifier.")
        else:
            slot_key = (semester, str(pathway), slot_identifier)
            if slot_key in slot_keys:
                errors.append(
                    f"Duplicate slot_identifier '{slot_identifier}' in semester {semester}, pathway {pathway}."
                )
            slot_keys.add(slot_key)

        if code is not None:
            if not isinstance(code, str) or not code.strip():
                errors.append(f"Course at index {index} has an invalid course_code.")
            else:
                course_key = (semester, str(pathway), code)
                if course_key in course_keys:
                    errors.append(f"Duplicate course code '{code}' in semester {semester}, pathway {pathway}.")
                course_keys.add(course_key)

        if course.get("is_selection_slot") is True and isinstance(slot_identifier, str):
            if not course.get("elective_group_code"):
                errors.append(f"Selection slot '{slot_identifier}' has no elective_group_code.")
            if course.get("selection_rule") not in {"SELECT_ONE", "SELECT_MULTIPLE"}:
                errors.append(f"Selection slot '{slot_identifier}' has an unsupported selection_rule.")
            key = (semester, str(pathway), code if code is not None else slot_identifier)
            slots_by_key[key] = course
        elif course.get("is_selection_slot") is False:
            if course.get("elective_group_code") is not None:
                errors.append(f"Non-selection course '{slot_identifier}' must not have elective_group_code.")

    groups = catalog.get("elective_groups")
    if not isinstance(groups, list):
        errors.append("Catalog elective_groups must be a list.")
        groups = []
    group_codes: set[str] = set()
    matched_slots: set[tuple[int, str, str]] = set()
    for index, group in enumerate(groups):
        if not isinstance(group, dict):
            errors.append(f"Elective group at index {index} must be an object.")
            continue
        group_code = group.get("group_code")
        if not isinstance(group_code, str) or not group_code.strip() or group_code in group_codes:
            errors.append(f"Elective group at index {index} has a missing or duplicate group_code.")
        else:
            group_codes.add(group_code)
        semester = group.get("semester")
        pathway = group.get("pathway_code")
        slot_course_code = group.get("slot_course_code")
        slot_ref = slot_course_code if slot_course_code is not None else group.get("slot_identifier")
        key = (semester, str(pathway), slot_ref)
        # For a no-code slot, the group points to the stable local slot identifier.
        if key not in slots_by_key:
            errors.append(f"Elective group '{group_code}' does not match a declared selection slot.")
        else:
            matched_slots.add(key)
            slot = slots_by_key[key]
            if group_code != slot.get("elective_group_code"):
                errors.append(f"Elective group '{group_code}' does not match its slot's elective_group_code.")

        if pathway not in pathway_codes:
            errors.append(f"Elective group '{group_code}' references undeclared pathway '{pathway}'.")
        if not isinstance(semester, int) or semester not in levels:
            errors.append(f"Elective group '{group_code}' references an undeclared semester.")
        if group.get("selection_rule") not in {"SELECT_ONE", "SELECT_MULTIPLE"}:
            errors.append(f"Elective group '{group_code}' has an unsupported selection_rule.")

        options = group.get("options")
        if not isinstance(options, list):
            errors.append(f"Elective group '{group_code}' must have an options list.")
            continue
        if not options and not group.get("options_note"):
            errors.append(f"Elective group '{group_code}' has no options and needs an explanatory options_note.")
        option_codes: set[str] = set()
        for option_index, option in enumerate(options):
            if (
                not isinstance(option, dict)
                or not isinstance(option.get("course_code"), str)
                or not option.get("course_code", "").strip()
                or not isinstance(option.get("course_title"), str)
                or not option.get("course_title", "").strip()
            ):
                errors.append(f"Elective group '{group_code}' has an incomplete option at index {option_index}.")
                continue
            if option["course_code"] in option_codes:
                errors.append(f"Elective group '{group_code}' repeats option code '{option['course_code']}'.")
            option_codes.add(option["course_code"])

    for key, slot in slots_by_key.items():
        if key not in matched_slots:
            errors.append(f"Selection slot '{slot.get('slot_identifier')}' has no matching elective group.")

    return errors


def main() -> int:
    """Validate a catalogue JSON file from the command line."""
    parser = argparse.ArgumentParser(description="Validate an EcoQuiz AI curriculum catalogue JSON file.")
    parser.add_argument("catalog_path", type=Path, help="Path to the curriculum catalogue JSON file")
    args = parser.parse_args()

    try:
        with args.catalog_path.open("r", encoding="utf-8") as catalog_file:
            catalog = json.load(catalog_file)
    except FileNotFoundError:
        parser.error(f"Catalogue file not found: {args.catalog_path}")
    except json.JSONDecodeError as exc:
        parser.error(f"Invalid JSON in {args.catalog_path}: {exc}")

    errors = validate_catalog(catalog)
    if errors:
        print(f"Catalogue validation failed with {len(errors)} error(s):")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"Catalogue is structurally valid: {args.catalog_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
