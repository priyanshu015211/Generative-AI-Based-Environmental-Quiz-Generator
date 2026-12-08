"""Tests for the JSON-backed detailed VTU syllabus catalogue."""

from src.curriculum.syllabus_service import (
    annotate_courses_with_syllabus,
    get_course_syllabus,
    get_withheld_course_reason,
    load_syllabus_catalog,
)


def test_verified_syllabus_catalog_loads_four_semester_four_courses():
    catalog = load_syllabus_catalog()

    assert catalog["curriculum_code"] == "VTU-BE-AIML-2025"
    assert catalog["semester"] == 4
    assert catalog["source"]["verification_status"] == "VERIFIED"
    assert len(catalog["courses"]) == 4
    assert {course["course_code"] for course in catalog["courses"]} == {
        "1BAI402",
        "1BAI403",
        "1BAI404",
        "1BCS407",
    }


def test_each_verified_course_has_five_numbered_modules():
    catalog = load_syllabus_catalog()

    for course in catalog["courses"]:
        assert course["verification_status"] == "VERIFIED"
        assert course["semester"] == 4
        assert [module["module_number"] for module in course["modules"]] == [1, 2, 3, 4, 5]
        assert all(module["title"] and module["topics"] for module in course["modules"])


def test_course_lookup_returns_only_verified_records():
    catalog = load_syllabus_catalog()

    syllabus = get_course_syllabus(catalog, "1BAI403")

    assert syllabus is not None
    assert syllabus["course_title"] == "Database Management Systems"
    assert syllabus["verification_status"] == "VERIFIED"


def test_known_semester_mismatch_is_withheld_with_reason():
    catalog = load_syllabus_catalog()

    assert get_course_syllabus(catalog, "1BAI401") is None
    reason = get_withheld_course_reason(catalog, "1BAI401")
    assert reason is not None
    assert "Semester 3" in reason
    assert "Semester 4" in reason


def test_course_annotation_distinguishes_available_withheld_and_not_imported():
    catalog = load_syllabus_catalog()
    courses = [
        {"course_code": "1BAI402", "course_title": "Design and Analysis of Algorithms"},
        {"course_code": "1BAI401", "course_title": "Discrete Mathematics and Optimization Techniques"},
        {"course_code": "1BCS302", "course_title": "Object Oriented Programming with Java"},
        {"course_code": None, "slot_identifier": "SEM4-NCMC", "course_title": "NCMC"},
    ]

    annotated = annotate_courses_with_syllabus(courses, catalog)

    assert [item["syllabus_status"] for item in annotated] == [
        "AVAILABLE",
        "PENDING_REVIEW",
        "NOT_IMPORTED",
        "NOT_APPLICABLE",
    ]
    assert annotated[0]["syllabus_module_count"] == 5
    assert annotated[1]["syllabus_module_count"] == 0
    assert "Semester 3" in annotated[1]["syllabus_note"]
    assert "Semester 4" in annotated[1]["syllabus_note"]


def test_empty_module_list_is_not_reported_as_available():
    catalog = {
        "courses": [
            {
                "course_code": "EMPTY100",
                "verification_status": "VERIFIED",
                "modules": [],
            }
        ],
        "withheld_course_records": [],
    }

    assert get_course_syllabus(catalog, "EMPTY100") is None
    annotated = annotate_courses_with_syllabus(
        [{"course_code": "EMPTY100", "course_title": "Empty syllabus"}], catalog
    )
    assert annotated[0]["syllabus_status"] == "NOT_IMPORTED"
