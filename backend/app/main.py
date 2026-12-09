"""FastAPI application for EcoQuiz AI.

The current version reads curriculum and quiz content from local JSON files.
It intentionally has no SQL or persistent server-side student storage.
"""

from __future__ import annotations

import os
import re
import uuid
import secrets
from datetime import date
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from src.analytics.performance_service import build_attempt_record, build_performance_summary
from src.ai_generation.evs_ai_service import ai_is_configured, generate_questions
from src.ai_generation.draft_store import QuestionDraftStore
from src.chatbot.evs_tutor_service import ask_tutor
from src.video_recommendation.youtube_service import search_evs_videos, youtube_is_configured
from src.curriculum.evs_service import (
    DEFAULT_SCHOOL_EVS_BANK_PATH,
    DEFAULT_SCHOOL_EVS_CATALOG_PATH,
    DEFAULT_COLLEGE_EVS_QUESTIONS_PATH,
    DEFAULT_COLLEGE_EVS_MANIFEST_PATH,
    DEFAULT_SCHOOL_EVS_REGISTRY_PATH,
    find_environmental_courses,
    find_school_evs_bundle,
    find_school_evs_pending_scope,
    get_college_evs_options,
    get_school_evs_options,
    load_college_evs_manifest,
    load_college_evs_questions,
    load_evs_catalog,
    load_school_evs_question_bank,
    load_school_evs_registry,
    load_school_evs_bundles,
    select_evs_questions,
    validate_school_evs_question_bank,
)
from src.curriculum.evs_quality_service import derive_learner_stage, get_stage_policy
from src.curriculum.college_evs_mapping_service import load_vtu_bcs508_bundle, build_vtu_bcs508_options
from src.student_profile import (
    build_student_profile,
    build_school_student_profile,
    get_school_profile_options,
    load_school_board_catalog,
    get_available_semesters,
    get_pathway_options_for_semester,
    load_curriculum_catalog,
)

from .schemas import (
    CreateEVSQuizRequest,
    QuizSubmission,
    StudentProfileRequest,
    SchoolProfileRequest,
    EVSProfileContextRequest,
    GenerateEVSQuestionsRequest,
    EVSTutorRequest,
    ReviewGeneratedQuestionRequest,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")
CATALOG_PATH = (
    PROJECT_ROOT / "data" / "curricula" / "college" / "vtu" / "be_aiml_2025.json"
)
SCHOOL_BOARD_CATALOG_PATH = (
    PROJECT_ROOT / "data" / "curricula" / "schools" / "board_catalog.json"
)
SCHOOL_EVS_CATALOG_PATH = DEFAULT_SCHOOL_EVS_CATALOG_PATH
SCHOOL_EVS_QUESTION_BANK_PATH = DEFAULT_SCHOOL_EVS_BANK_PATH
COLLEGE_EVS_QUESTIONS_PATH = DEFAULT_COLLEGE_EVS_QUESTIONS_PATH
COLLEGE_EVS_MANIFEST_PATH = DEFAULT_COLLEGE_EVS_MANIFEST_PATH
SCHOOL_EVS_REGISTRY_PATH = DEFAULT_SCHOOL_EVS_REGISTRY_PATH
COLLEGE_2022_PROFILE_PATH = PROJECT_ROOT / "data" / "curricula" / "college" / "vtu" / "be_aiml_2022_evs_profile.json"

app = FastAPI(
    title="EcoQuiz AI API",
    version="1.0.0",
    description="EVS-only learning and assessment API for school and college learners, with JSON curriculum context and session analytics.",
)

allowed_origins = [
    item.strip()
    for item in os.getenv(
        "ECOQUIZ_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if item.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# Read-only content is loaded from the versioned project JSON files.
CATALOG: dict[str, Any] = load_curriculum_catalog(CATALOG_PATH)
SCHOOL_BOARD_CATALOG: dict[str, Any] = load_school_board_catalog(SCHOOL_BOARD_CATALOG_PATH)
SCHOOL_EVS_CATALOG: dict[str, Any] = load_evs_catalog(SCHOOL_EVS_CATALOG_PATH)
SCHOOL_EVS_BANK: dict[str, Any] = load_school_evs_question_bank(SCHOOL_EVS_QUESTION_BANK_PATH)
SCHOOL_EVS_VALID_QUESTIONS, SCHOOL_EVS_QUESTION_ISSUES = validate_school_evs_question_bank(
    SCHOOL_EVS_BANK, SCHOOL_EVS_CATALOG
)
COLLEGE_EVS_MANIFEST: dict[str, Any] = load_college_evs_manifest(COLLEGE_EVS_MANIFEST_PATH)
COLLEGE_EVS_VALID_QUESTIONS = load_college_evs_questions(COLLEGE_EVS_QUESTIONS_PATH)
SCHOOL_EVS_REGISTRY = load_school_evs_registry(SCHOOL_EVS_REGISTRY_PATH)
SCHOOL_EVS_BUNDLES = load_school_evs_bundles(SCHOOL_EVS_REGISTRY)
COLLEGE_CATALOG_2022 = load_curriculum_catalog(COLLEGE_2022_PROFILE_PATH)
VTU_BCS508_BUNDLE = load_vtu_bcs508_bundle()
VTU_BCS508_OPTIONS = build_vtu_bcs508_options(VTU_BCS508_BUNDLE)

# Quiz attempts are deliberately in-memory for this no-database milestone.
# Restarting the API clears active attempts; progress is not persisted.
QUIZ_SESSIONS: dict[str, dict[str, Any]] = {}
QUIZ_ATTEMPTS: list[dict[str, Any]] = []
AI_DRAFT_STORE = QuestionDraftStore()
AI_USAGE: dict[tuple[str, str, str], int] = {}
YOUTUBE_PROJECT_USAGE: dict[str, int] = {}
YOUTUBE_PROJECT_DAILY_LIMIT = 80  # Leave headroom below the default 100 search.list calls/day.


def _enforce_ai_daily_limit(learner_id: str, action: str, limit: int) -> None:
    day_key = date.today().isoformat()
    key = (learner_id, action, day_key)
    used = AI_USAGE.get(key, 0)
    if used >= limit:
        raise HTTPException(status_code=429, detail=f"Daily {action} limit reached ({limit}). Try again tomorrow.")
    AI_USAGE[key] = used + 1


def _enforce_youtube_daily_limits(learner_id: str) -> None:
    day_key = date.today().isoformat()
    project_used = YOUTUBE_PROJECT_USAGE.get(day_key, 0)
    if project_used >= YOUTUBE_PROJECT_DAILY_LIMIT:
        raise HTTPException(status_code=429, detail="The EcoQuiz daily YouTube search budget has been reached. Try again tomorrow.")
    _enforce_ai_daily_limit(learner_id, "YouTube video searches", 8)
    YOUTUBE_PROJECT_USAGE[day_key] = project_used + 1


def _resolve_evs_ai_context(payload: EVSProfileContextRequest) -> dict[str, Any]:
    """Resolve only the exact profile/topic currently supported by the EVS catalogues."""
    if payload.education_system == "SCHOOL":
        bundle = find_school_evs_bundle(
            SCHOOL_EVS_BUNDLES, payload.board_code, payload.grade_code,
            payload.academic_session, payload.medium_of_instruction,
        )
        if not bundle or bundle["validation_issues"]:
            raise HTTPException(status_code=404, detail="No verified EVS catalogue is available for this exact school profile.")
        catalogue = bundle["catalogue"]
        topic = next((item for item in catalogue.get("topics", []) if item.get("topic_id") == payload.topic_id), None)
        if topic is None:
            raise HTTPException(status_code=404, detail="That EVS topic is not in the selected school catalogue.")
        grade_number = int(catalogue.get("curriculum", {}).get("grade_number"))
        stage = derive_learner_stage("SCHOOL", grade_number)
        source_ids = set(topic.get("source_ids", []))
        sources = [item for item in catalogue.get("sources", []) if not source_ids or item.get("source_id") in source_ids]
        profile_scope = {
            "education_system": "SCHOOL", "board_code": payload.board_code,
            "grade_code": payload.grade_code, "academic_session": payload.academic_session,
            "medium_of_instruction": payload.medium_of_instruction,
        }
        return {
            "topic": topic, "sources": sources, "profile_scope": profile_scope,
            "stage_policy": get_stage_policy(stage),
            "scope_note": catalogue.get("scope_notice", "Source-linked EVS school curriculum subset."),
        }

    if payload.semester is None or not payload.pathway_code:
        raise HTTPException(status_code=422, detail="A college profile with semester and pathway is required.")
    if payload.scheme_code == "2022":
        if payload.semester != 5 or payload.pathway_code != "COMMON":
            raise HTTPException(status_code=404, detail="The imported VTU EVS syllabus mapping is limited to 2022 Scheme Semester V BCS508.")
        options = VTU_BCS508_OPTIONS
        topic = next((item for item in options.get("topics", []) if item.get("topic_id") == payload.topic_id), None)
        if topic is None:
            raise HTTPException(status_code=404, detail="That topic is not in the BCS508 environmental syllabus.")
        catalogue = VTU_BCS508_BUNDLE["catalogue"]
        return {
            "topic": topic, "sources": catalogue.get("sources", []),
            "profile_scope": {"education_system": "UNIVERSITY", "scheme_code": "2022", "semester": 5, "course_code": "BCS508"},
            "stage_policy": get_stage_policy("COLLEGE"),
            "scope_note": "Direct topic mapping to the official VTU B.E. AIML 2022 Scheme BCS508 Environmental Studies and E-Waste Management course. Generated questions remain draft practice material, not official VTU questions.",
        }

    if payload.semester not in get_available_semesters(CATALOG):
        raise HTTPException(status_code=422, detail="The selected VTU 2025 semester is not available in the loaded profile catalogue.")
    pathways = {item["pathway_code"] for item in get_pathway_options_for_semester(CATALOG, payload.semester)}
    if payload.pathway_code not in pathways:
        raise HTTPException(status_code=422, detail="The selected pathway does not belong to that semester.")
    questions = []
    for raw in COLLEGE_EVS_VALID_QUESTIONS:
        row = raw.copy()
        row["topic_id"] = re.sub(r"[^a-z0-9]+", "-", str(row.get("topic", "")).casefold()).strip("-")
        row["concept"] = row.get("topic")
        row["concept_id"] = row["topic_id"]
        questions.append(row)
    options = get_college_evs_options(questions, COLLEGE_EVS_MANIFEST, semester=payload.semester)
    topic = next((item for item in options.get("topics", []) if item.get("topic_id") == payload.topic_id), None)
    if topic is None:
        raise HTTPException(status_code=404, detail="That general EVS topic is not available.")
    return {
        "topic": topic, "sources": [],
        "profile_scope": {"education_system": "UNIVERSITY", "scheme_code": "2025", "semester": payload.semester, "pathway_code": payload.pathway_code},
        "stage_policy": get_stage_policy("COLLEGE"),
        "scope_note": "General college-level EVS practice only. No specific university syllabus source is attached to this topic.",
    }


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ecoquiz-api", "version": app.version}


@app.get("/api/curriculum")
def get_curriculum() -> dict[str, Any]:
    """Return only the university programme and semester context needed by profiles."""
    semesters = [
        {
            "semester": semester,
            "label": f"Semester {semester}",
            "pathways": get_pathway_options_for_semester(CATALOG, semester),
        }
        for semester in get_available_semesters(CATALOG)
    ]
    return {
        "program": CATALOG.get("program", {}),
        "curriculum": CATALOG.get("curriculum", {}),
        "source": CATALOG.get("source", {}),
        "semesters": semesters,
        "scope_note": "Academic profile context only. The active learning and assessment experience is EVS-only; technical course content is not exposed.",
    }


@app.get("/api/curriculum/semesters/{semester}/courses", include_in_schema=False)
def retired_course_listing(semester: int, pathway_code: str = "COMMON") -> dict[str, Any]:
    raise HTTPException(status_code=410, detail="General course listings are outside EcoQuiz AI's EVS-only scope.")


@app.get("/api/curriculum/semesters/{semester}/courses/{course_code}/syllabus", include_in_schema=False)
def retired_course_syllabus(semester: int, course_code: str, pathway_code: str = "COMMON") -> dict[str, Any]:
    raise HTTPException(status_code=410, detail="Non-EVS course syllabi are outside EcoQuiz AI's EVS-only scope.")


@app.get("/api/education/options")
def get_education_options() -> dict[str, Any]:
    """Return profile choices and the exact EVS curriculum scopes currently imported."""
    school_options = get_school_profile_options(SCHOOL_BOARD_CATALOG)
    loaded_catalogues = []
    for entry in SCHOOL_EVS_REGISTRY.get("imported_catalogues", []):
        key = (
            entry.get("board_code", "").upper(), entry.get("grade_code", "").upper(),
            entry.get("academic_session", ""), entry.get("medium_of_instruction", "").casefold(),
        )
        bundle = SCHOOL_EVS_BUNDLES.get(key)
        if bundle is None:
            continue
        cat = bundle["catalogue"]
        loaded_catalogues.append({
            "catalog_id": cat.get("catalog_id"), "board_code": key[0], "grade_code": key[1],
            "academic_session": key[2], "medium_of_instruction": key[3],
            "topic_count": len(cat.get("topics", [])),
            "question_count": len(bundle["valid_questions"]),
            "learner_stage": entry.get("learner_stage"),
            "status": cat.get("catalogue_status"),
            "learning_area": cat.get("curriculum", {}).get("learning_area"),
            "scope_notice": cat.get("scope_notice"),
        })
    school_options["loaded_evs_catalogues"] = loaded_catalogues
    school_options["pending_evs_scopes"] = SCHOOL_EVS_REGISTRY.get("pending_scopes", [])
    return {
        "education_systems": [
            {"code": "SCHOOL", "label": "School education"},
            {"code": "UNIVERSITY", "label": "College / university"},
        ],
        "school": school_options,
        "college": {
            "currently_loaded_programmes": [
                {
                    "program_code": CATALOG.get("program", {}).get("program_code"),
                    "program_name": CATALOG.get("program", {}).get("program_name"),
                    "authority": CATALOG.get("source", {}).get("authority"),
                    "curriculum_code": CATALOG.get("curriculum", {}).get("curriculum_code"),
                    "coverage_status": "GENERAL_COLLEGE_EVS_PRACTICE_ONLY",
                },
                {
                    "program_code": COLLEGE_CATALOG_2022.get("program", {}).get("program_code"),
                    "program_name": COLLEGE_CATALOG_2022.get("program", {}).get("program_name"),
                    "curriculum_code": COLLEGE_CATALOG_2022.get("curriculum", {}).get("curriculum_code"),
                    "scheme_code": "2022", "coverage_status": "BCS508_SEMESTER_V_EVS_MAPPED",
                    "course_code": "BCS508",
                },
            ],
            "available_schemes": [
                {"scheme_code": "2025", "label": "VTU B.E. AIML 2025 scheme", "scope": "General college EVS practice; no course-specific mapping in the imported profile."},
                {"scheme_code": "2022", "label": "VTU B.E. AIML 2022 scheme", "scope": "BCS508 Environmental Studies and E-Waste Management, Semester V only."},
            ],
            "scope_note": "The 2025 profile provides general college-level EVS practice. University syllabus alignment is available only for the explicitly mapped BCS508 record in the 2022 scheme.",
        },
    }


@app.get("/api/evs/options")
def get_evs_options_endpoint(
    education_system: str = Query(min_length=5, max_length=20),
    board_code: str | None = Query(default=None, max_length=30),
    grade_code: str | None = Query(default=None, max_length=20),
    academic_session: str | None = Query(default=None, max_length=7),
    medium_of_instruction: str | None = Query(default=None, max_length=60),
    semester: int | None = Query(default=None, ge=1, le=8),
    scheme_code: str = Query(default="2025", pattern="^(2022|2025)$"),
    pathway_code: str | None = Query(default=None, max_length=10),
) -> dict[str, Any]:
    """Return exact profile-matched EVS topics, modules, question counts and QA status."""
    if education_system == "SCHOOL":
        bundle = find_school_evs_bundle(SCHOOL_EVS_BUNDLES, board_code, grade_code, academic_session, medium_of_instruction)
        requested = {
            "board_code": board_code, "grade_code": grade_code,
            "academic_session": academic_session, "medium_of_instruction": medium_of_instruction,
        }
        if not bundle:
            pending = find_school_evs_pending_scope(SCHOOL_EVS_REGISTRY, board_code, grade_code, academic_session)
            return {
                "available": False, "education_system": "SCHOOL", "bank_type": "SCHOOL_EVS_PENDING_VERIFICATION",
                "profile_scope": requested, "topics": [], "question_types": [], "difficulties": [],
                "question_counts": [], "question_count": 0,
                "coverage_status": (pending or {}).get("status", "EVS_NOT_IMPORTED"),
                "content_note": (pending or {}).get("message", "No source-verified EVS-only catalogue exists for this exact board, class, session and medium."),
            }
        cat, bank = bundle["catalogue"], bundle["bank"]
        grade_number = cat.get("curriculum", {}).get("grade_number")
        stage = derive_learner_stage("SCHOOL", int(grade_number))
        return get_school_evs_options(cat, bank, bundle["valid_questions"], bundle["validation_issues"], learner_stage=stage)

    if education_system == "UNIVERSITY":
        if semester is None or not pathway_code:
            raise HTTPException(status_code=422, detail="A saved college profile with semester and pathway is required to view college EVS options.")
        if scheme_code == "2022":
            if semester != 5 or pathway_code != "COMMON":
                return {"available": False, "education_system": "UNIVERSITY", "profile_scope": {"scheme_code": "2022", "semester": semester}, "topics": [], "question_count": 0, "content_note": "The imported 2022 Scheme EVS mapping is limited to BCS508 in Semester V. Other semesters are not imported."}
            return build_vtu_bcs508_options(VTU_BCS508_BUNDLE)
        if semester not in get_available_semesters(CATALOG):
            raise HTTPException(status_code=422, detail="The selected semester is not available in the loaded VTU 2025 profile catalogue.")
        pathway_codes = {item["pathway_code"] for item in get_pathway_options_for_semester(CATALOG, semester)}
        if pathway_code not in pathway_codes:
            raise HTTPException(status_code=422, detail="The selected pathway does not belong to that semester.")
        environment_courses = find_environmental_courses(CATALOG, semester, pathway_code)
        return get_college_evs_options(
            COLLEGE_EVS_VALID_QUESTIONS, COLLEGE_EVS_MANIFEST,
            semester=semester, environmental_courses=environment_courses, learner_stage="COLLEGE",
        )

    raise HTTPException(status_code=422, detail="Select a supported school or university education profile.")


@app.post("/api/profile/school")
def create_school_student_profile(payload: SchoolProfileRequest) -> dict[str, Any]:
    profile, errors = build_school_student_profile(
        SCHOOL_BOARD_CATALOG,
        board_code=payload.board_code, grade_code=payload.grade_code,
        academic_session=payload.academic_session,
        medium_of_instruction=payload.medium_of_instruction,
        study_stream=payload.study_stream, student_name=payload.student_name,
        institution_name=payload.institution_name,
    )
    if errors or profile is None:
        raise HTTPException(status_code=422, detail=errors or ["Could not create school profile."])
    bundle = find_school_evs_bundle(SCHOOL_EVS_BUNDLES, payload.board_code, payload.grade_code, payload.academic_session, payload.medium_of_instruction)
    grade_number = profile.get("grade_number")
    learner_stage = derive_learner_stage("SCHOOL", int(grade_number))
    if bundle:
        cat, questions = bundle["catalogue"], bundle["valid_questions"]
        coverage = {
            "status": "EVS_AVAILABLE", "topic_count": len(cat.get("topics", [])),
            "question_count": len(questions), "catalog_id": cat.get("catalog_id"),
            "editorial_review_required": True,
            "message": "A source-linked EVS topic catalogue and draft practice bank are available for this exact profile.",
        }
        profile.update({
            "evs_catalogue_status": cat.get("catalogue_status"),
            "evs_topic_count": coverage["topic_count"], "evs_question_count": coverage["question_count"],
            "evs_catalog_id": coverage["catalog_id"], "learner_stage": learner_stage,
        })
    else:
        pending = find_school_evs_pending_scope(SCHOOL_EVS_REGISTRY, payload.board_code, payload.grade_code, payload.academic_session)
        coverage = {
            "status": "EVS_NOT_IMPORTED", "source_check_status": (pending or {}).get("status", "EVS_ONLY_SOURCE_REVIEW_PENDING"), "topic_count": 0,
            "question_count": 0, "editorial_review_required": False,
            "message": (pending or {}).get("message", "Your profile is saved, but no source-verified EVS content is imported for this selection."),
        }
        profile["learner_stage"] = learner_stage
    return {"profile": profile, "coverage": coverage}


@app.post("/api/profile")
def create_student_profile(payload: StudentProfileRequest) -> dict[str, Any]:
    catalog = COLLEGE_CATALOG_2022 if payload.scheme_code == "2022" else CATALOG
    profile, errors = build_student_profile(
        catalog=catalog, semester=payload.semester, pathway_code=payload.pathway_code,
        student_name=payload.student_name, institution_name=payload.institution_name,
    )
    if errors or profile is None:
        raise HTTPException(status_code=422, detail=errors or ["Could not create profile."])
    if payload.scheme_code == "2022":
        return {
            "profile": profile,
            "coverage": {
                "status": "SYLLABUS_MAPPED_EVS_AVAILABLE", "question_bank_id": VTU_BCS508_OPTIONS["bank_id"],
                "course_code": "BCS508", "course_title": "Environmental Studies and E-Waste Management",
                "message": "VTU B.E. AIML 2022 Scheme Semester V BCS508 has a source-linked five-module EVS catalogue and draft practice questions.",
            },
        }
    return {
        "profile": profile,
        "coverage": {
            "status": "GENERAL_COLLEGE_EVS_AVAILABLE",
            "question_bank_id": COLLEGE_EVS_MANIFEST.get("question_bank_id"),
            "curriculum_alignment": COLLEGE_EVS_MANIFEST.get("curriculum_alignment"),
            "message": "General college-level EVS practice is available; it is not mapped to the VTU 2025 Semester syllabus.",
        },
    }


@app.get("/api/quiz/options", include_in_schema=False)
def retired_general_quiz_options() -> dict[str, Any]:
    raise HTTPException(status_code=410, detail="Use the profile-specific EVS options endpoint at /api/evs/options.")


@app.get("/api/question-bank/options", include_in_schema=False)
def get_curriculum_question_bank_options() -> dict[str, Any]:
    """Retired endpoint: non-EVS course question banks are no longer active."""
    raise HTTPException(status_code=410, detail="Non-EVS course question banks are retired. Use /api/evs/options.")


@app.post("/api/quiz/curriculum", include_in_schema=False)
def retired_curriculum_quiz() -> dict[str, Any]:
    raise HTTPException(status_code=410, detail="Non-EVS course quizzes are retired. Use /api/quiz/evs.")


@app.post("/api/quiz/evs")
def create_evs_quiz(payload: CreateEVSQuizRequest) -> dict[str, Any]:
    """Create an EVS quiz only from the exact board/class or university-scheme bank."""
    if payload.education_system == "SCHOOL":
        bundle = find_school_evs_bundle(SCHOOL_EVS_BUNDLES, payload.board_code, payload.grade_code, payload.academic_session, payload.medium_of_instruction)
        if not bundle or bundle["validation_issues"]:
            raise HTTPException(status_code=404, detail="No validated EVS question bank is available for that exact school profile.")
        if payload.question_type != "Mixed":
            raise HTTPException(status_code=422, detail="School EVS quizzes currently use mixed question formats.")
        cat, bank, questions = bundle["catalogue"], bundle["bank"], bundle["valid_questions"]
        topic = next((item for item in cat.get("topics", []) if item.get("topic_id") == payload.topic_id), None)
        bank_id = bank.get("question_bank_id")
        content_notice = bank.get("content_notice")
        learner_stage = derive_learner_stage("SCHOOL", int(cat.get("curriculum", {}).get("grade_number")))
        profile_context = {
            "education_system": "SCHOOL", "board_code": payload.board_code,
            "grade_code": payload.grade_code, "academic_session": payload.academic_session,
            "medium_of_instruction": payload.medium_of_instruction, "learner_stage": learner_stage,
        }
    elif payload.education_system == "UNIVERSITY":
        if payload.semester is None or not payload.pathway_code:
            raise HTTPException(status_code=422, detail="A saved college profile with semester and pathway is required for college EVS quizzes.")
        learner_stage = "COLLEGE"
        if payload.scheme_code == "2022":
            if payload.semester != 5 or payload.pathway_code != "COMMON":
                raise HTTPException(status_code=404, detail="The imported BCS508 mapping is only available for VTU AIML 2022 Scheme Semester V.")
            questions = VTU_BCS508_BUNDLE["questions"]
            options = VTU_BCS508_OPTIONS
            topic = next((item for item in options.get("topics", []) if item.get("topic_id") == payload.topic_id), None)
            bank_id = options.get("bank_id")
            content_notice = options.get("content_note")
            profile_context = {"education_system": "UNIVERSITY", "scheme_code": "2022", "semester": 5, "pathway_code": "COMMON", "course_code": "BCS508", "learner_stage": learner_stage}
        else:
            if payload.semester not in get_available_semesters(CATALOG):
                raise HTTPException(status_code=422, detail="The selected semester is not available in the loaded VTU 2025 profile catalogue.")
            pathway_codes = {item["pathway_code"] for item in get_pathway_options_for_semester(CATALOG, payload.semester)}
            if payload.pathway_code not in pathway_codes:
                raise HTTPException(status_code=422, detail="The selected pathway does not belong to that semester.")
            questions = []
            for raw in COLLEGE_EVS_VALID_QUESTIONS:
                row = raw.copy()
                row["topic_id"] = re.sub(r"[^a-z0-9]+", "-", str(row.get("topic", "")).casefold()).strip("-")
                row["concept"] = row.get("topic")
                row["concept_id"] = row["topic_id"]
                questions.append(row)
            options = get_college_evs_options(questions, COLLEGE_EVS_MANIFEST, semester=payload.semester)
            topic = next((item for item in options["topics"] if item["topic_id"] == payload.topic_id), None)
            bank_id = COLLEGE_EVS_MANIFEST.get("question_bank_id")
            content_notice = COLLEGE_EVS_MANIFEST.get("content_notice")
            if payload.question_type == "Mixed":
                raise HTTPException(status_code=422, detail="Choose a specific format for general college EVS practice.")
            profile_context = {"education_system": "UNIVERSITY", "scheme_code": "2025", "semester": payload.semester, "pathway_code": payload.pathway_code, "learner_stage": learner_stage}
    else:
        raise HTTPException(status_code=422, detail="Only school and university EVS profiles are supported.")

    if topic is None:
        raise HTTPException(status_code=404, detail="That EVS topic is not available for the selected profile.")
    try:
        selected = select_evs_questions(
            questions, topic_id=payload.topic_id, preferred_difficulty=payload.difficulty,
            count=payload.count, question_type=payload.question_type, learner_stage=learner_stage,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    quiz_id = str(uuid.uuid4())
    session_questions: list[dict[str, Any]] = []
    public_questions: list[dict[str, Any]] = []
    for question in selected:
        question_id = str(uuid.uuid4())
        stored = {**question, "question_id": question_id}
        session_questions.append(stored)
        public_questions.append({
            "question_id": question_id, "question": question["question"],
            "type": question["type"], "difficulty": question["difficulty"],
            "options": question.get("options") or ["True", "False"],
            "topic_id": question.get("topic_id"), "topic": question.get("topic"),
            "concept_id": question.get("concept_id"), "concept": question.get("concept"),
            "chapter_title": question.get("chapter_title"), "module_number": question.get("module_number"),
        })

    session_metadata = {
        "mode": "EVS", "bank_id": bank_id, "topic_id": payload.topic_id,
        "topic": topic.get("topic_name") or topic.get("topic"),
        "difficulty": payload.difficulty,
        "learner_stage": learner_stage,
        "question_type": "Mixed formats" if payload.question_type == "Mixed" else payload.question_type,
        "content_notice": content_notice, **profile_context,
    }
    QUIZ_SESSIONS[quiz_id] = {
        "learner_id": payload.learner_id, **session_metadata,
        "questions": session_questions, "result": None,
    }
    return {"quiz_id": quiz_id, **session_metadata, "question_count": len(public_questions), "questions": public_questions}


@app.post("/api/quiz", include_in_schema=False)
def retired_generic_quiz() -> dict[str, Any]:
    raise HTTPException(status_code=410, detail="Only profile-specific EVS quizzes are supported. Use /api/quiz/evs.")


@app.post("/api/quiz/{quiz_id}/submit")
def submit_quiz(quiz_id: str, payload: QuizSubmission) -> dict[str, Any]:
    session = QUIZ_SESSIONS.get(quiz_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Quiz not found or the API session has expired.")
    if session.get("mode") != "EVS":
        raise HTTPException(status_code=410, detail="Only EVS quiz sessions can be submitted.")
    if session["result"] is not None:
        raise HTTPException(status_code=409, detail="This quiz has already been submitted.")

    question_ids = {question["question_id"] for question in session["questions"]}
    unknown_ids = set(payload.answers) - question_ids
    if unknown_ids:
        raise HTTPException(status_code=422, detail="Submission contains an unknown question identifier.")

    results = []
    score = 0
    for question in session["questions"]:
        question_id = question["question_id"]
        selected_answer = payload.answers.get(question_id)
        is_correct = selected_answer == question["answer"]
        score += int(is_correct)
        results.append(
            {
                "question_id": question_id,
                "question": question["question"],
                "selected_answer": selected_answer,
                "correct_answer": question["answer"],
                "is_correct": is_correct,
                "explanation": question.get("explanation", "No explanation supplied."),
                "course_code": question.get("course_code"),
                "module_number": question.get("module_number"),
                "module_title": question.get("module_title"),
                "concept": question.get("concept"),
                "concept_id": question.get("concept_id"),
                "topic_id": question.get("topic_id"),
                "chapter_id": question.get("chapter_id"),
                "chapter_title": question.get("chapter_title"),
                "topic": question.get("topic") or session.get("topic"),
                "board_code": session.get("board_code"),
                "grade_code": session.get("grade_code"),
                "education_system": session.get("education_system"),
            }
        )

    total = len(session["questions"])
    result = {
        "quiz_id": quiz_id,
        "topic": session["topic"],
        "difficulty": session["difficulty"],
        "question_type": session["question_type"],
        "mode": session.get("mode", "GENERAL"),
        "education_system": session.get("education_system"),
        "board_code": session.get("board_code"),
        "grade_code": session.get("grade_code"),
        "semester": session.get("semester"),
        "topic_id": session.get("topic_id"),
        "academic_session": session.get("academic_session"),
        "medium_of_instruction": session.get("medium_of_instruction"),
        "course_code": session.get("course_code"),
        "course_title": session.get("course_title"),
        "pathway_code": session.get("pathway_code"),
        "module_number": session.get("module_number"),
        "module_title": session.get("module_title"),
        "content_notice": session.get("content_notice"),
        "learner_stage": session.get("learner_stage"),
        "score": score,
        "total": total,
        "accuracy": round(score / total, 4) if total else 0,
        "results": results,
    }
    session["result"] = result
    QUIZ_ATTEMPTS.append(
        build_attempt_record(
            learner_id=session.get("learner_id", "anonymous"),
            quiz_id=quiz_id,
            session=session,
            result=result,
        )
    )
    return {**result, "attempt_recorded": True}


@app.get("/api/analytics/summary")
def get_analytics_summary(
    learner_id: str = Query(
        default="anonymous",
        min_length=3,
        max_length=80,
        pattern=r"^[A-Za-z0-9._:-]+$",
    ),
) -> dict[str, Any]:
    """Return in-memory progress for one anonymous browser learner identifier."""
    learner_attempts = [
        attempt for attempt in QUIZ_ATTEMPTS
        if attempt.get("learner_id") == learner_id
    ]
    return build_performance_summary(learner_attempts)


@app.get("/api/ai/status")
def get_ai_status() -> dict[str, Any]:
    return {
        "question_generation_configured": ai_is_configured(),
        "tutor_configured": ai_is_configured(),
        "provider": "OpenAI Responses API" if ai_is_configured() else None,
        "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini") if ai_is_configured() else None,
        "youtube_configured": youtube_is_configured(),
        "draft_storage": "JSON_FILE",
        "educator_review_configured": bool(os.getenv("EDUCATOR_REVIEW_TOKEN", "").strip()),
        "note": "AI output is draft-only and requires educator/reviewer approval before manual export into an active question bank.",
    }


@app.post("/api/ai/questions/generate")
def generate_evs_question_draft(payload: GenerateEVSQuestionsRequest) -> dict[str, Any]:
    if not ai_is_configured():
        raise HTTPException(status_code=503, detail="AI is not configured. Add OPENAI_API_KEY to .env and restart the backend.")
    context = _resolve_evs_ai_context(payload)
    policy = context["stage_policy"]
    if payload.difficulty not in policy["allowed_difficulties"]:
        raise HTTPException(status_code=422, detail=f"{payload.difficulty} difficulty is not available for {policy['label']}.")
    _enforce_ai_daily_limit(payload.learner_id, "question generation", 10)
    try:
        questions = generate_questions(context, difficulty=payload.difficulty, question_type=payload.question_type, count=payload.count)
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    draft_id = str(uuid.uuid4())
    source_ids = [item.get("source_id") for item in context.get("sources", []) if item.get("source_id")]
    questions = [
        {**question, "source_ids": source_ids, "content_origin": "AI_GENERATED_EVS_DRAFT",
         "alignment_note": "AI-generated practice content derived from the selected EVS topic context; educator review required."}
        for question in questions
    ]
    row = AI_DRAFT_STORE.add_set(
        draft_id=draft_id, learner_id=payload.learner_id, context=context,
        questions=questions, generation={"difficulty": payload.difficulty, "question_type": payload.question_type, "count": payload.count, "provider": os.getenv("OPENAI_MODEL", "gpt-4o-mini")},
    )
    return {"draft": row, "review_notice": "AI-generated questions are unapproved drafts. They have not been added to the active EVS question bank."}


@app.get("/api/ai/question-drafts")
def list_evs_question_drafts(
    learner_id: str = Query(min_length=3, max_length=80, pattern=r"^[A-Za-z0-9._:-]+$"),
    status: str | None = Query(default=None, pattern="^(PENDING_REVIEW|PARTIALLY_REVIEWED|REVIEWED|APPROVED_FOR_MANUAL_EXPORT)$"),
) -> dict[str, Any]:
    return {"drafts": AI_DRAFT_STORE.list_for_learner(learner_id, status=status), "storage_mode": "JSON_FILE"}


def _require_educator_reviewer(token: str | None) -> None:
    expected = os.getenv("EDUCATOR_REVIEW_TOKEN", "").strip()
    if not expected:
        raise HTTPException(status_code=503, detail="Educator review is not configured. Set EDUCATOR_REVIEW_TOKEN on the backend.")
    if not token or not secrets.compare_digest(token, expected):
        raise HTTPException(status_code=403, detail="A valid educator review token is required.")


@app.get("/api/ai/question-drafts/review-queue")
def get_educator_review_queue(x_educator_token: str | None = Header(default=None)) -> dict[str, Any]:
    _require_educator_reviewer(x_educator_token)
    return {"drafts": AI_DRAFT_STORE.list_pending_for_review(), "storage_mode": "JSON_FILE"}


@app.post("/api/ai/question-drafts/{draft_id}/{question_id}/review")
def review_evs_question_draft(
    draft_id: str,
    question_id: str,
    payload: ReviewGeneratedQuestionRequest,
    x_educator_token: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_educator_reviewer(x_educator_token)
    row = AI_DRAFT_STORE.review_question(
        draft_id=draft_id, question_id=question_id,
        decision=payload.decision, reviewer_note=payload.reviewer_note,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Draft question not found.")
    return {"draft": row, "active_bank_updated": False, "note": "Educator review is recorded. Approved questions remain separate from active quiz banks until a controlled manual export is performed."}


@app.post("/api/ai/tutor/chat")
def chat_with_evs_tutor(payload: EVSTutorRequest) -> dict[str, Any]:
    if not ai_is_configured():
        raise HTTPException(status_code=503, detail="AI tutor is not configured. Add OPENAI_API_KEY to .env and restart the backend.")
    context = _resolve_evs_ai_context(payload)
    _enforce_ai_daily_limit(payload.learner_id, "tutor messages", 50)
    try:
        return ask_tutor(
            learner_id=payload.learner_id, session_id=payload.session_id,
            context=context, message=payload.message,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/videos/recommendations")
def get_evs_video_recommendations(payload: EVSProfileContextRequest) -> dict[str, Any]:
    context = _resolve_evs_ai_context(payload)
    topic = context["topic"]
    topic_name = topic.get("topic_name") or topic.get("topic") or "Environmental Studies"
    concepts = [item.get("concept_name") for item in topic.get("concepts", []) if item.get("concept_name")]
    query_topic = f"{topic_name} {' '.join(concepts[:3])}".strip()
    stage = context["stage_policy"]["learner_stage"]
    if youtube_is_configured():
        # Local prototype guardrail. A real deployment needs shared rate limiting
        # and quota accounting across all application instances.
        _enforce_youtube_daily_limits(payload.learner_id)
    try:
        result = search_evs_videos(query_topic, learner_stage=stage)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {**result, "topic_id": payload.topic_id, "learner_stage": stage, "profile_scope": context["profile_scope"]}


@app.get("/api/learning/plan")
def get_personalized_learning_plan(
    learner_id: str = Query(default="anonymous", min_length=3, max_length=80, pattern=r"^[A-Za-z0-9._:-]+$"),
    learner_stage: str | None = Query(default=None, pattern="^(EARLY_FOUNDATION|FOUNDATION|MIDDLE|SECONDARY|SENIOR_SECONDARY|COLLEGE)$"),
) -> dict[str, Any]:
    from src.analytics.learning_plan_service import build_personalized_learning_plan
    learner_attempts = [attempt for attempt in QUIZ_ATTEMPTS if attempt.get("learner_id") == learner_id]
    return build_personalized_learning_plan(learner_attempts, learner_stage=learner_stage)
