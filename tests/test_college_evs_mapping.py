from src.curriculum.college_evs_mapping_service import load_vtu_bcs508_bundle, build_vtu_bcs508_options


def test_vtu_bcs508_is_limited_to_2022_scheme_semester_five():
    bundle = load_vtu_bcs508_bundle()
    catalogue = bundle["catalogue"]
    assert catalogue["curriculum"]["scheme_code"] == "2022"
    assert catalogue["curriculum"]["semester"] == 5
    assert catalogue["course"]["course_code"] == "BCS508"
    assert not bundle["mapping_issues"]


def test_bcs508_questions_are_mapped_to_all_five_syllabus_modules():
    bundle = load_vtu_bcs508_bundle()
    options = build_vtu_bcs508_options(bundle)
    assert options["available"] is True
    assert options["question_count"] == 77
    assert [row["question_count"] for row in options["topics"]] == [18, 25, 15, 14, 5]
    assert {row["module_number"] for row in options["topics"]} == {1, 2, 3, 4, 5}


def test_bcs508_mapping_excludes_unrelated_general_college_questions():
    bundle = load_vtu_bcs508_bundle()
    ids = {row["question_id"] for row in bundle["questions"]}
    assert all("DBMS" not in value and "MACHINE-LEARNING" not in value for value in ids)
    assert all(row["course_code"] == "BCS508" and row["scheme_code"] == "2022" for row in bundle["questions"])


def test_bcs508_questions_remain_drafts_pending_educator_review():
    bundle = load_vtu_bcs508_bundle()
    assert all(row["editorial_status"] in {"DRAFT_REVIEW_REQUIRED", "REVIEW_RECOMMENDED"} for row in bundle["questions"])
