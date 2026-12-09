"""Tests for multi-board school profile options and validation."""

from pathlib import Path

import pytest

from src.student_profile import (
    build_school_student_profile,
    get_school_profile_options,
    load_school_board_catalog,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BOARD_CATALOG_PATH = PROJECT_ROOT / "data" / "curricula" / "schools" / "board_catalog.json"


@pytest.fixture()
def catalog():
    return load_school_board_catalog(BOARD_CATALOG_PATH)


def test_school_board_catalog_contains_cbse_cisce_and_karnataka(catalog):
    options = get_school_profile_options(catalog)
    assert {board["board_code"] for board in options["boards"]} == {
        "CBSE", "CISCE", "KARNATAKA_STATE"
    }
    assert options["default_academic_session"] == "2026-27"


def test_cbse_profile_supports_class_six_without_claiming_syllabus_imported(catalog):
    profile, errors = build_school_student_profile(
        catalog,
        board_code="CBSE",
        grade_code="CLASS_6",
        student_name=" Student ",
        institution_name=" School ",
        medium_of_instruction="English",
    )
    assert errors == []
    assert profile is not None
    assert profile["education_system"] == "SCHOOL"
    assert profile["board_code"] == "CBSE"
    assert profile["grade_number"] == 6
    assert profile["level_label"] == "Class 6"
    assert profile["student_name"] == "Student"
    assert profile["institution_name"] == "School"
    assert profile["subject_catalogue_status"] == "NOT_IMPORTED"
    assert profile["subject_count"] == 0
    assert profile["verification_status"] == "SOURCE_LINKED_NOT_IMPORTED"


def test_cisce_grade_nine_and_ten_use_icse_pathway(catalog):
    for grade_code in ("CLASS_9", "CLASS_10"):
        profile, errors = build_school_student_profile(
            catalog, board_code="CISCE", grade_code=grade_code
        )
        assert errors == []
        assert profile["stage_code"] == "ICSE"


def test_cisce_grade_eleven_and_twelve_use_isc_pathway(catalog):
    for grade_code in ("CLASS_11", "CLASS_12"):
        profile, errors = build_school_student_profile(
            catalog, board_code="CISCE", grade_code=grade_code, study_stream="SCIENCE"
        )
        assert errors == []
        assert profile["stage_code"] == "ISC"
        assert profile["study_stream"] == "SCIENCE"


def test_karnataka_pre_university_levels_remain_puc_not_ordinary_class_labels(catalog):
    first_year, first_errors = build_school_student_profile(
        catalog, board_code="KARNATAKA_STATE", grade_code="PUC_I"
    )
    second_year, second_errors = build_school_student_profile(
        catalog, board_code="KARNATAKA_STATE", grade_code="PUC_II"
    )
    assert first_errors == second_errors == []
    assert first_year["level_label"].startswith("PUC I")
    assert first_year["grade_number"] == 11
    assert second_year["level_label"].startswith("PUC II")
    assert second_year["grade_number"] == 12
    assert first_year["stage_code"] == second_year["stage_code"] == "KARNATAKA_PUC"


def test_rejects_grade_not_available_under_selected_board(catalog):
    profile, errors = build_school_student_profile(
        catalog, board_code="CBSE", grade_code="PUC_I"
    )
    assert profile is None
    assert errors == ["The selected class or PUC year is not available for this board."]


def test_rejects_unsupported_school_board(catalog):
    profile, errors = build_school_student_profile(
        catalog, board_code="UNSUPPORTED", grade_code="CLASS_6"
    )
    assert profile is None
    assert errors == ["Select a supported school board."]


def test_stream_is_not_allowed_for_classes_below_eleven(catalog):
    profile, errors = build_school_student_profile(
        catalog, board_code="CBSE", grade_code="CLASS_10", study_stream="SCIENCE"
    )
    assert profile is None
    assert any("only be selected for Classes 11–12" in error for error in errors)


def test_stream_is_optional_for_senior_secondary(catalog):
    profile, errors = build_school_student_profile(
        catalog, board_code="CBSE", grade_code="CLASS_11"
    )
    assert errors == []
    assert profile["study_stream"] is None


@pytest.mark.parametrize("session", ["2026", "26-27", "2026/27", "2026-2028"])
def test_rejects_invalid_academic_session_format(catalog, session):
    profile, errors = build_school_student_profile(
        catalog, board_code="CBSE", grade_code="CLASS_6", academic_session=session
    )
    assert profile is None
    assert any("YYYY-YY" in error for error in errors)


def test_rejects_blank_medium(catalog):
    profile, errors = build_school_student_profile(
        catalog, board_code="CBSE", grade_code="CLASS_6", medium_of_instruction="  "
    )
    assert profile is None
    assert "Enter the medium of instruction." in errors


def test_school_profile_options_explicitly_mark_subject_data_missing(catalog):
    options = get_school_profile_options(catalog)
    assert all(board["subject_catalogue_status"] == "NOT_IMPORTED" for board in options["boards"])
    assert all(board["source_urls"] for board in options["boards"])


def test_rejects_non_consecutive_academic_session(catalog):
    profile, errors = build_school_student_profile(
        catalog, board_code="CBSE", grade_code="CLASS_6", academic_session="2026-28"
    )
    assert profile is None
    assert any("consecutive academic session" in error for error in errors)
