"""Strict question-to-module alignment for imported university EVS syllabi."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.curriculum.evs_quality_service import audit_question_bank, get_stage_policy

PROJECT_ROOT = Path(__file__).resolve().parents[2]
COURSE_CATALOG_PATH = PROJECT_ROOT / "data/curricula/college/vtu/be_aiml_2022_bcs508_evs.json"
QUESTION_MAPPING_PATH = PROJECT_ROOT / "data/question_banks/college/vtu_aiml_2022_bcs508_question_mapping.json"
COURSE_EXTRA_QUESTIONS_PATH = PROJECT_ROOT / "data/question_banks/college/vtu_aiml_2022_bcs508_evs_questions.json"
GENERAL_QUESTIONS_PATH = PROJECT_ROOT / "data/questions.json"


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_vtu_bcs508_bundle() -> dict[str, Any]:
    """Load BCS508 only for the VTU B.E. AIML 2022 Scheme, Semester V."""
    catalogue = _read_json(COURSE_CATALOG_PATH)
    mapping_data = _read_json(QUESTION_MAPPING_PATH)
    general_questions = _read_json(GENERAL_QUESTIONS_PATH)
    extra_bank = _read_json(COURSE_EXTRA_QUESTIONS_PATH)
    all_questions = general_questions + extra_bank.get("questions", [])

    if catalogue.get("course", {}).get("course_code") != "BCS508":
        raise ValueError("Expected the official BCS508 environmental course record.")
    if catalogue.get("curriculum", {}).get("scheme_code") != "2022":
        raise ValueError("BCS508 mapping must remain attached to the 2022 scheme.")
    if mapping_data.get("course_code") != "BCS508" or mapping_data.get("scheme_code") != "2022":
        raise ValueError("The question mapping does not match the BCS508 2022 scheme scope.")

    by_id = {question.get("question_id"): question for question in all_questions if question.get("question_id")}
    modules = {int(row["module_number"]): row for row in catalogue.get("modules", [])}
    mapped: list[dict[str, Any]] = []
    issues: list[str] = []
    seen: set[str] = set()
    mapping_ids = set()
    for row in mapping_data.get("mappings", []):
        question_id = row.get("question_id")
        if not question_id or question_id in mapping_ids:
            issues.append(f"Missing or duplicate mapping question_id: {question_id}")
            continue
        mapping_ids.add(question_id)
        question = by_id.get(question_id)
        module = modules.get(int(row.get("module_number", 0)))
        if question is None or module is None:
            issues.append(f"Unknown question or module for mapping: {question_id}")
            continue
        if question_id in seen:
            issues.append(f"Question is mapped more than once: {question_id}")
            continue
        seen.add(question_id)
        mapped.append({
            **question,
            "topic_id": f"VTU-BCS508-M{module['module_number']}",
            "topic": module["module_title"],
            "concept_id": f"VTU-BCS508-M{module['module_number']}-CONCEPT",
            "concept": module["module_title"],
            "chapter_title": module["module_title"],
            "module_number": module["module_number"],
            "course_code": "BCS508",
            "scheme_code": "2022",
            "source_ids": mapping_data.get("source_ids", []),
            "mapping_basis": row.get("mapping_basis"),
            "mapping_status": row.get("mapping_status"),
        })

    expected_modules = {int(row["module_number"]) for row in catalogue.get("modules", [])}
    mapped_modules = {row["module_number"] for row in mapped}
    missing_modules = sorted(expected_modules - mapped_modules)
    if missing_modules:
        issues.append(f"No questions mapped to BCS508 modules: {missing_modules}")

    return {
        "catalogue": catalogue,
        "mapping": mapping_data,
        "questions": mapped,
        "mapping_issues": issues,
    }


def build_vtu_bcs508_options(bundle: dict[str, Any]) -> dict[str, Any]:
    catalogue = bundle["catalogue"]
    questions = bundle["questions"]
    modules = []
    topic_format_counts: dict[str, dict[str, int]] = {}
    for module in catalogue.get("modules", []):
        module_no = int(module["module_number"])
        topic_id = f"VTU-BCS508-M{module_no}"
        rows = [question for question in questions if question["topic_id"] == topic_id]
        type_counts = {kind: sum(1 for row in rows if row.get("type") == kind) for kind in ("MCQ", "True/False", "Scenario-based")}
        modules.append({
            "topic_id": topic_id,
            "topic_name": module["module_title"],
            "topic_description": " • ".join(module.get("topics", [])),
            "module_number": module_no,
            "question_count": len(rows),
            "question_types": [kind for kind, count in type_counts.items() if count >= 3],
            "mapping_status": "SOURCE_ALIGNED_DRAFT_REVIEW_REQUIRED",
            "concepts": [{"concept_id": f"VTU-BCS508-M{module_no}-CONCEPT", "concept_name": module["module_title"]}],
        })
        topic_format_counts[topic_id] = type_counts

    quality_report = audit_question_bank(questions)
    stage_policy = get_stage_policy("COLLEGE")
    return {
        "available": bool(questions) and not bundle["mapping_issues"],
        "bank_id": "VTU-BE-AIML-2022-BCS508-EVS",
        "bank_type": "UNIVERSITY_SYLLABUS_ALIGNED_EVS_PRACTICE",
        "education_system": "UNIVERSITY",
        "profile_scope": {"scheme_code": "2022", "semester": 5, "course_code": "BCS508"},
        "curriculum_alignment": "DIRECT_COURSE_MODULE_MAPPING",
        "course": catalogue.get("course", {}),
        "learner_stage": "COLLEGE",
        "difficulty_guidance": stage_policy,
        "topics": modules,
        "question_types": ["MCQ", "True/False", "Scenario-based"],
        "difficulties": ["Easy", "Medium", "Hard"],
        "question_counts": [n for n in (3, 4, 5) if any(row["question_count"] >= n for row in modules)],
        "topic_format_counts": topic_format_counts,
        "question_count": len(questions),
        "quality_report": quality_report,
        "editorial_review_required": True,
        "content_note": "Questions are original EcoQuiz practice drafts mapped to the official VTU BCS508 module outline. They are not official VTU examination questions and require educator review.",
        "sources": catalogue.get("sources", []),
        "mapping_issues": bundle["mapping_issues"],
    }
