"""Tests for the source-linked CBSE Class 6 school curriculum catalogue."""

from copy import deepcopy

from src.curriculum.school_curriculum_service import (
    get_school_curriculum_catalog,
    load_school_curriculum_catalog,
    summarise_school_curriculum,
    validate_school_curriculum_catalog,
)


def test_cbse_class6_catalogue_loads_and_has_expected_scope():
    catalogue = load_school_curriculum_catalog()
    summary = summarise_school_curriculum(catalogue)

    assert catalogue["catalogue_status"] == "PARTIALLY_IMPORTED"
    assert catalogue["curriculum"]["board_code"] == "CBSE"
    assert catalogue["curriculum"]["grade_code"] == "CLASS_6"
    assert catalogue["curriculum"]["academic_session"] == "2026-27"
    assert catalogue["curriculum"]["medium_of_instruction"] == "English"
    assert summary["subject_count"] == 7
    assert summary["chapter_count"] == 34
    assert summary["framework_count"] == 1
    assert summary["question_bank_status"] == "NOT_IMPORTED"


def test_catalogue_contains_math_chapter_index_and_ciet_activity_references():
    catalogue = load_school_curriculum_catalog()
    mathematics = next(item for item in catalogue["subjects"] if item["subject_name"] == "Mathematics")

    assert len(mathematics["chapters"]) == 10
    assert mathematics["chapters"][0]["chapter_title"] == "Patterns in Mathematics"
    assert mathematics["chapters"][-1]["chapter_title"] == "The Other Side of Zero"
    assert all(
        activity["source_id"] == "ncert_ciet_grade6_activities"
        for chapter in mathematics["chapters"]
        for activity in chapter["learning_activity_references"]
    )


def test_science_and_social_studies_indexes_are_explicitly_partial():
    catalogue = load_school_curriculum_catalog()
    science = next(item for item in catalogue["subjects"] if item["subject_name"] == "Science")
    social = next(item for item in catalogue["subjects"] if item["subject_name"] == "Social Science")

    assert science["chapter_index_complete"] is False
    assert science["missing_chapter_numbers_in_ciet_activity_register"] == [1]
    assert social["chapter_index_complete"] is False
    assert social["chapter_numbers_not_listed_in_ciet_activity_register"] == [6, 7, 9, 10, 12, 13]
    assert {chapter["chapter_number"] for chapter in social["chapters"]} == {1, 2, 3, 4, 5, 8, 11, 14}


def test_non_chapter_subjects_are_not_given_invented_chapter_lists():
    catalogue = load_school_curriculum_catalog()
    references = [subject for subject in catalogue["subjects"] if subject["subject_name"] in {
        "Arts", "Physical Education and Well-being", "Vocational Education"
    }]

    assert len(references) == 3
    assert all(subject["chapters"] == [] for subject in references)
    assert all(subject["record_status"] == "SUBJECT_AND_TEXTBOOK_REFERENCE_ONLY" for subject in references)


def test_r3_policy_does_not_preselect_a_language():
    catalogue = load_school_curriculum_catalog()
    policy = catalogue["language_policy"]

    assert policy["class_6_r3_implementation_required_for_2026_27"] is True
    assert policy["r3_language_selection"] == "SCHOOL_SELECTED"
    assert policy["student_language_selection_recorded"] is None
    assert {item["language_name"] for item in catalogue["language_textbook_references"]} == {
        "Hindi", "Urdu", "Sanskrit"
    }


def test_ct_ai_is_a_cross_curricular_framework_not_a_standalone_subject():
    catalogue = load_school_curriculum_catalog()
    framework = catalogue["cross_curricular_frameworks"][0]

    assert framework["is_standalone_subject"] is False
    assert framework["annual_hours_total"] == 100
    components = {item["component_name"]: item for item in framework["components"]}
    assert components["Advanced Computational Thinking"]["annual_hours"] == 40
    assert components["Introduction to AI Literacy"]["annual_hours"] == 20
    assert components["Interdisciplinary Projects"]["annual_hours"] is None


def test_catalogue_matches_only_exact_supported_curriculum_profile():
    catalogue = load_school_curriculum_catalog()
    found = get_school_curriculum_catalog(
        catalogue,
        board_code="cbse",
        grade_code="class_6",
        academic_session="2026-27",
        medium_of_instruction="english",
    )
    assert found is not None
    assert found["catalog_id"] == catalogue["catalog_id"]

    for overrides in (
        {"board_code": "CISCE"},
        {"grade_code": "CLASS_7"},
        {"academic_session": "2025-26"},
        {"medium_of_instruction": "Kannada"},
    ):
        parameters = {
            "board_code": "CBSE",
            "grade_code": "CLASS_6",
            "academic_session": "2026-27",
            "medium_of_instruction": "English",
        }
        parameters.update(overrides)
        assert get_school_curriculum_catalog(catalogue, **parameters) is None


def test_lookup_returns_a_defensive_copy():
    catalogue = load_school_curriculum_catalog()
    result = get_school_curriculum_catalog(
        catalogue,
        board_code="CBSE",
        grade_code="CLASS_6",
        academic_session="2026-27",
        medium_of_instruction="English",
    )
    result["subjects"].clear()
    assert len(catalogue["subjects"]) == 7


def test_validator_detects_duplicate_subject_and_chapter_numbers():
    catalogue = deepcopy(load_school_curriculum_catalog())
    duplicate_subject = deepcopy(catalogue["subjects"][0])
    duplicate_chapter = deepcopy(catalogue["subjects"][1]["chapters"][0])
    catalogue["subjects"].append(duplicate_subject)
    catalogue["subjects"][1]["chapters"].append(duplicate_chapter)

    issues = validate_school_curriculum_catalog(catalogue)
    assert any("Duplicate subject_code" in issue for issue in issues)
    assert any("duplicate chapter_number" in issue for issue in issues)


def test_question_bank_is_not_claimed_as_imported():
    catalogue = load_school_curriculum_catalog()
    assert catalogue["question_bank_status"] == "NOT_IMPORTED"
    assert any("No CBSE Class 6 question bank" in warning for warning in catalogue["catalogue_warnings"])
