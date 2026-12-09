"""Unit tests for EVS-only curriculum and question-bank services."""

from copy import deepcopy

from src.curriculum.evs_service import (
    get_college_evs_options,
    get_school_evs_options,
    load_college_evs_manifest,
    load_college_evs_questions,
    load_evs_catalog,
    load_school_evs_question_bank,
    select_evs_questions,
    validate_school_evs_question_bank,
)


def test_school_evs_catalogue_contains_only_environmental_topics():
    catalogue = load_evs_catalog()
    names = {topic["topic_name"] for topic in catalogue["topics"]}
    assert catalogue["curriculum"]["board_code"] == "CBSE"
    assert catalogue["curriculum"]["grade_code"] == "CLASS_6"
    assert names == {
        "Biodiversity and Habitats", "Endangered Species and Conservation",
        "Natural Resources", "Water Conservation", "Forests and Soil",
        "Waste Reduction and Recycling",
    }
    assert all("Math" not in name and "English" not in name for name in names)


def test_school_evs_question_bank_has_36_review_required_questions():
    catalogue = load_evs_catalog()
    bank = load_school_evs_question_bank()
    questions, issues = validate_school_evs_question_bank(bank, catalogue)
    assert issues == []
    assert len(questions) == 36
    assert all(item["editorial_status"] == "DRAFT_REVIEW_REQUIRED" for item in questions)
    assert all(item["topic_id"] in {topic["topic_id"] for topic in catalogue["topics"]} for item in questions)


def test_school_question_bank_validator_rejects_mismatched_topic_label():
    catalogue = load_evs_catalog()
    bank = deepcopy(load_school_evs_question_bank())
    bank["questions"][0]["topic"] = "Mathematics"
    accepted, issues = validate_school_evs_question_bank(bank, catalogue)
    assert len(accepted) == 35
    assert any("topic label does not match" in issue for issue in issues)


def test_school_evs_options_show_topic_level_counts_and_source_links():
    catalogue = load_evs_catalog()
    bank = load_school_evs_question_bank()
    valid, issues = validate_school_evs_question_bank(bank, catalogue)
    options = get_school_evs_options(catalogue, bank, valid, issues)
    assert options["available"] is True
    assert options["question_count"] == 36
    assert len(options["topics"]) == 6
    assert all(item["question_count"] == 6 for item in options["topics"])
    assert len(options["sources"]) >= 3


def test_college_bank_is_general_evs_and_has_105_questions():
    questions = load_college_evs_questions()
    manifest = load_college_evs_manifest()
    options = get_college_evs_options(questions, manifest, semester=4)
    assert len(questions) == 105
    assert options["question_count"] == 105
    assert len(options["topics"]) == 7
    assert options["curriculum_alignment"] == "NOT_MAPPED_TO_A_SPECIFIC_UNIVERSITY_OR_SEMESTER"
    assert all(topic["topic_name"] in manifest["topics"] for topic in options["topics"])


def test_evs_question_selector_returns_only_the_selected_topic_and_format():
    questions = load_college_evs_questions()
    options = get_college_evs_options(questions, load_college_evs_manifest())
    climate = next(topic for topic in options["topics"] if topic["topic_name"] == "Climate Change")
    selected = select_evs_questions(
        questions_with_topic_ids(questions), topic_id=climate["topic_id"],
        preferred_difficulty="Easy", count=3, question_type="MCQ",
    )
    assert len(selected) == 3
    assert all(item["topic"] == "Climate Change" for item in selected)
    assert all(item["type"] == "MCQ" for item in selected)


def questions_with_topic_ids(questions):
    import re
    rows = []
    for item in questions:
        row = item.copy()
        row["topic_id"] = re.sub(r"[^a-z0-9]+", "-", row["topic"].casefold()).strip("-")
        rows.append(row)
    return rows
