"""Tests for the VTU B.E. AIML curriculum catalogue seed."""

import copy
import json
from pathlib import Path

from src.curriculum.catalog_validator import validate_catalog


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = PROJECT_ROOT / "data" / "curricula" / "college" / "vtu" / "be_aiml_2025.json"


def load_catalog():
    with CATALOG_PATH.open(encoding="utf-8") as catalog_file:
        return json.load(catalog_file)


def test_vtu_aiml_catalog_is_structurally_valid():
    catalog = load_catalog()
    assert validate_catalog(catalog) == []


def test_catalog_identifies_the_selected_programme_and_scheme():
    catalog = load_catalog()
    assert catalog["program"]["program_name"] == "B.E. in Artificial Intelligence and Machine Learning"
    assert catalog["curriculum"]["scheme_code"] == "2025"
    assert catalog["curriculum"]["academic_year"] == "2025-26"
    assert catalog["source"]["verification_status"] == "VERIFIED"


def test_catalog_covers_semesters_three_to_eight_only():
    catalog = load_catalog()
    semester_numbers = [level["level_number"] for level in catalog["academic_levels"]]
    assert semester_numbers == [3, 4, 5, 6, 7, 8]
    assert 1 not in semester_numbers and 2 not in semester_numbers


def test_scheme_a_and_scheme_b_are_kept_separate():
    catalog = load_catalog()
    sem7_pathways = {course["pathway_code"] for course in catalog["courses"] if course["semester"] == 7}
    sem8_pathways = {course["pathway_code"] for course in catalog["courses"] if course["semester"] == 8}
    assert sem7_pathways == {"A", "B"}
    assert sem8_pathways == {"A", "B"}


def test_environmental_science_project_is_recorded_without_invented_topics():
    catalog = load_catalog()
    project = next(
        course for course in catalog["courses"]
        if course["course_code"] == "1BEP408"
    )
    assert project["semester"] == 4
    assert project["course_title"] == "Environmental Science Project"
    assert "detailed unit/topic content is not inferred" in project["notes"]
    assert "chapters" not in catalog
    assert "concepts" not in catalog


def test_math_course_code_matches_catalogue_transcription():
    catalog = load_catalog()
    math_course = next(
        course for course in catalog["courses"]
        if course["semester"] == 3 and course["course_title"] == "Probability, Distributions and Statistics"
    )
    assert math_course["course_code"] == "1BMATCS301"


def test_catalog_rejects_an_unmatched_selection_slot():
    catalog = copy.deepcopy(load_catalog())
    catalog["elective_groups"] = [
        group for group in catalog["elective_groups"]
        if group["group_code"] != "SEM4-NCMC"
    ]
    errors = validate_catalog(catalog)
    assert any("Selection slot 'SEM4-NCMC' has no matching elective group." in error for error in errors)


def test_catalog_rejects_duplicate_option_codes_within_a_group():
    catalog = copy.deepcopy(load_catalog())
    group = next(group for group in catalog["elective_groups"] if group["group_code"] == "SEM3-AEC")
    group["options"].append(copy.deepcopy(group["options"][0]))
    errors = validate_catalog(catalog)
    assert any("repeats option code" in error for error in errors)
