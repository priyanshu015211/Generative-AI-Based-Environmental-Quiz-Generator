"""Tests for strict curriculum-to-question-bank mappings."""

from collections import Counter

from src.curriculum.question_bank_service import (
    get_question_bank_options,
    load_curriculum_question_bank,
    select_curriculum_questions,
    validate_curriculum_question_bank,
)
from src.curriculum.syllabus_service import load_syllabus_catalog
from src.student_profile import load_curriculum_catalog


def test_curriculum_question_bank_loads_sixty_draft_questions():
    bank = load_curriculum_question_bank()

    assert bank["question_bank_id"] == "VTU-BE-AIML-2025-SEM4-PRACTICE"
    assert bank["curriculum_code"] == "VTU-BE-AIML-2025"
    assert len(bank["questions"]) == 60
    assert all(item["editorial_status"] == "DRAFT_REVIEW_REQUIRED" for item in bank["questions"])


def test_all_questions_match_verified_scheme_course_module_and_exact_syllabus_topic():
    bank = load_curriculum_question_bank()
    syllabus = load_syllabus_catalog()
    curriculum = load_curriculum_catalog()

    accepted, issues = validate_curriculum_question_bank(bank, syllabus, curriculum)

    assert issues == []
    assert len(accepted) == 60
    assert {item["course_code"] for item in accepted} == {
        "1BAI402", "1BAI403", "1BAI404", "1BCS407"
    }
    assert all(item["semester"] == 4 and item["pathway_code"] == "COMMON" for item in accepted)


def test_question_bank_has_three_questions_per_module_and_fifteen_per_course():
    bank = load_curriculum_question_bank()
    syllabus = load_syllabus_catalog()
    curriculum = load_curriculum_catalog()
    accepted, issues = validate_curriculum_question_bank(bank, syllabus, curriculum)

    assert not issues
    by_course = Counter(item["course_code"] for item in accepted)
    by_module = Counter((item["course_code"], item["module_number"]) for item in accepted)
    assert set(by_course.values()) == {15}
    assert len(by_module) == 20
    assert set(by_module.values()) == {3}


def test_options_expose_verified_course_module_and_concept_coverage():
    bank = load_curriculum_question_bank()
    syllabus = load_syllabus_catalog()
    curriculum = load_curriculum_catalog()
    accepted, issues = validate_curriculum_question_bank(bank, syllabus, curriculum)
    options = get_question_bank_options(accepted, bank)

    assert not issues
    assert options["question_count"] == 60
    assert options["course_count"] == 4
    assert all(course["module_count"] == 5 for course in options["courses"])
    assert all(module["question_count"] == 3 for course in options["courses"] for module in course["modules"])
    assert options["editorial_review_required"] is True


def test_tampered_concept_is_filtered_instead_of_being_falsely_mapped():
    bank = load_curriculum_question_bank()
    syllabus = load_syllabus_catalog()
    curriculum = load_curriculum_catalog()
    bank["questions"][0]["concept"] = "A topic not present in this module"

    accepted, issues = validate_curriculum_question_bank(bank, syllabus, curriculum)

    assert len(accepted) == 59
    assert any("does not exactly match" in issue for issue in issues)


def test_question_bank_rejects_catalogue_mismatch():
    bank = load_curriculum_question_bank()
    syllabus = load_syllabus_catalog()
    curriculum = load_curriculum_catalog()
    curriculum["curriculum"]["curriculum_code"] = "OTHER-CURRICULUM"

    accepted, issues = validate_curriculum_question_bank(bank, syllabus, curriculum)

    assert accepted == []
    assert any("does not match the loaded curriculum catalogue" in issue for issue in issues)


def test_course_quiz_selection_returns_only_questions_for_selected_course():
    bank = load_curriculum_question_bank()
    syllabus = load_syllabus_catalog()
    curriculum = load_curriculum_catalog()
    accepted, issues = validate_curriculum_question_bank(bank, syllabus, curriculum)

    selected = select_curriculum_questions(
        accepted, course_code="1BAI403", preferred_difficulty="Easy", count=5
    )

    assert not issues
    assert len(selected) == 5
    assert {item["course_code"] for item in selected} == {"1BAI403"}


def test_module_quiz_selection_returns_exactly_three_questions_from_that_module():
    bank = load_curriculum_question_bank()
    syllabus = load_syllabus_catalog()
    curriculum = load_curriculum_catalog()
    accepted, _ = validate_curriculum_question_bank(bank, syllabus, curriculum)

    selected = select_curriculum_questions(
        accepted, course_code="1BAI404", module_number=4, preferred_difficulty="Hard", count=3
    )

    assert len(selected) == 3
    assert {(item["course_code"], item["module_number"]) for item in selected} == {("1BAI404", 4)}


def test_module_quiz_rejects_four_questions_until_bank_has_more_items():
    bank = load_curriculum_question_bank()
    syllabus = load_syllabus_catalog()
    curriculum = load_curriculum_catalog()
    accepted, _ = validate_curriculum_question_bank(bank, syllabus, curriculum)

    try:
        select_curriculum_questions(
            accepted, course_code="1BAI404", module_number=4, count=4
        )
    except ValueError as exc:
        assert "exactly 3" in str(exc)
    else:
        raise AssertionError("Expected module-specific count validation to fail.")


def test_each_module_has_one_question_per_supported_format_and_difficulty():
    bank = load_curriculum_question_bank()
    syllabus = load_syllabus_catalog()
    curriculum = load_curriculum_catalog()
    accepted, issues = validate_curriculum_question_bank(bank, syllabus, curriculum)

    assert not issues
    groups = {}
    for question in accepted:
        groups.setdefault((question["course_code"], question["module_number"]), []).append(question)

    for module_questions in groups.values():
        assert {item["type"] for item in module_questions} == {"MCQ", "True/False", "Scenario-based"}
        assert {item["difficulty"] for item in module_questions} == {"Easy", "Medium", "Hard"}
