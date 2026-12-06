"""Tests for JSON-backed student academic profile selection."""

from pathlib import Path

import pytest

from src.student_profile import (
    build_student_profile,
    get_available_semesters,
    get_courses_for_profile,
    get_pathway_options_for_semester,
    load_curriculum_catalog,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = (
    PROJECT_ROOT
    / "data"
    / "curricula"
    / "college"
    / "vtu"
    / "be_aiml_2025.json"
)


@pytest.fixture()
def catalog():
    return load_curriculum_catalog(CATALOG_PATH)


def test_loads_the_vtu_aiml_catalogue(catalog):
    assert catalog["program"]["program_code"] == "VTU-BE-AIML"
    assert catalog["curriculum"]["curriculum_code"] == "VTU-BE-AIML-2025"


def test_available_semesters_are_limited_to_catalogue_coverage(catalog):
    assert get_available_semesters(catalog) == [3, 4, 5, 6, 7, 8]


def test_semesters_three_to_six_only_offer_common_pathway(catalog):
    for semester in (3, 4, 5, 6):
        options = get_pathway_options_for_semester(catalog, semester)
        assert [option["pathway_code"] for option in options] == ["COMMON"]


def test_semesters_seven_and_eight_offer_scheme_a_and_b(catalog):
    for semester in (7, 8):
        options = get_pathway_options_for_semester(catalog, semester)
        assert {option["pathway_code"] for option in options} == {"A", "B"}


def test_builds_profile_for_common_semester_and_trims_optional_text(catalog):
    profile, errors = build_student_profile(
        catalog,
        semester=4,
        student_name="  Priyanshu  ",
        institution_name=" BMS Institute of Technology & Management ",
    )

    assert errors == []
    assert profile is not None
    assert profile["student_name"] == "Priyanshu"
    assert profile["institution_name"] == "BMS Institute of Technology & Management"
    assert profile["semester"] == 4
    assert profile["pathway_code"] == "COMMON"
    assert profile["curriculum_code"] == "VTU-BE-AIML-2025"
    assert profile["verification_status"] == "VERIFIED"


def test_builds_profile_for_scheme_a_and_scheme_b(catalog):
    for pathway in ("A", "B"):
        profile, errors = build_student_profile(catalog, semester=7, pathway_code=pathway)
        assert errors == []
        assert profile is not None
        assert profile["pathway_code"] == pathway
        assert profile["course_count"] > 0


def test_requires_final_year_pathway_selection(catalog):
    profile, errors = build_student_profile(catalog, semester=8)
    assert profile is None
    assert any("Choose Scheme A or Scheme B" in error for error in errors)


def test_rejects_a_final_year_pathway_for_common_semester(catalog):
    profile, errors = build_student_profile(catalog, semester=4, pathway_code="A")
    assert profile is None
    assert any("common curriculum pathway" in error for error in errors)


@pytest.mark.parametrize("semester", [1, 2, 9, 0, -1])
def test_rejects_semesters_not_in_the_catalogue(catalog, semester):
    profile, errors = build_student_profile(catalog, semester=semester)
    assert profile is None
    assert any("not currently available" in error for error in errors)


def test_rejects_non_integer_semester(catalog):
    profile, errors = build_student_profile(catalog, semester="4")
    assert profile is None
    assert errors == ["Select a valid semester."]


def test_course_preview_uses_only_selected_final_year_pathway(catalog):
    scheme_a_courses = get_courses_for_profile(catalog, 7, "A")
    scheme_b_courses = get_courses_for_profile(catalog, 7, "B")

    a_codes = {course["course_code"] for course in scheme_a_courses}
    b_codes = {course["course_code"] for course in scheme_b_courses}
    assert "1BAD701" in a_codes and "1BAD701" in b_codes
    assert a_codes == b_codes  # The scheme reuses the slot identifiers across both pathways.
    a_elective = next(c for c in scheme_a_courses if c["course_code"] == "1BXX702x")
    b_elective = next(c for c in scheme_b_courses if c["course_code"] == "1BXX702x")
    assert a_elective["course_title"] == "Professional Elective Course-III"
    assert "NPTEL/VTU Online Course" in b_elective["course_title"]


def test_course_preview_returns_empty_for_unavailable_semester(catalog):
    assert get_courses_for_profile(catalog, 2, "COMMON") == []


def test_catalogue_loader_reports_missing_file(tmp_path):
    missing_path = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError, match="Curriculum catalogue not found"):
        load_curriculum_catalog(missing_path)
