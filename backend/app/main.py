"""FastAPI application for EcoQuiz AI.

The current version reads curriculum and quiz content from local JSON files.
It intentionally has no SQL or persistent server-side student storage.
"""

from __future__ import annotations

import os
import re
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from src.analytics.performance_service import build_attempt_record, build_performance_summary
from src.curriculum.evs_service import (
    DEFAULT_SCHOOL_EVS_BANK_PATH,
    DEFAULT_SCHOOL_EVS_CATALOG_PATH,
    DEFAULT_COLLEGE_EVS_QUESTIONS_PATH,
    DEFAULT_COLLEGE_EVS_MANIFEST_PATH,
    find_environmental_courses,
    get_college_evs_options,
    get_school_evs_options,
    load_college_evs_manifest,
    load_college_evs_questions,
    load_evs_catalog,
    load_school_evs_question_bank,
    select_evs_questions,
    validate_school_evs_question_bank,
)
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
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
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

# Quiz attempts are deliberately in-memory for this no-database milestone.
# Restarting the API clears active attempts; progress is not persisted.
QUIZ_SESSIONS: dict[str, dict[str, Any]] = {}
QUIZ_ATTEMPTS: list[dict[str, Any]] = []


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
    """Return school board options and exact imported catalogue scopes."""
    school_options = get_school_profile_options(SCHOOL_BOARD_CATALOG)
    school_options["loaded_evs_catalogues"] = [
        {
            "catalog_id": SCHOOL_EVS_CATALOG.get("catalog_id"),
            "board_code": SCHOOL_EVS_CATALOG.get("curriculum", {}).get("board_code"),
            "grade_code": SCHOOL_EVS_CATALOG.get("curriculum", {}).get("grade_code"),
            "academic_session": SCHOOL_EVS_CATALOG.get("curriculum", {}).get("academic_session"),
            "medium_of_instruction": SCHOOL_EVS_CATALOG.get("curriculum", {}).get("medium_of_instruction"),
            "topic_count": len(SCHOOL_EVS_CATALOG.get("topics", [])),
            "question_count": len(SCHOOL_EVS_VALID_QUESTIONS),
            "status": "SOURCE_LINKED_PARTIAL_SCOPE",
        }
    ]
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
                    "coverage_status": "LOADED",
                }
            ],
            "scope_note": "Academic profiles retain VTU context, but the active question experience is limited to general college-level EVS practice. No non-EVS course question bank is exposed.",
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
    pathway_code: str | None = Query(default=None, max_length=10),
) -> dict[str, Any]:
    """Return only EVS topics and question counts for the selected education profile."""
    if education_system == "SCHOOL":
        expected = SCHOOL_EVS_CATALOG.get("curriculum", {})
        requested = {
            "board_code": board_code,
            "grade_code": grade_code,
            "academic_session": academic_session,
            "medium_of_instruction": medium_of_instruction,
        }
        matches = all(requested[key] == expected.get(key) for key in requested)
        if not matches:
            return {
                "available": False,
                "education_system": "SCHOOL",
                "bank_type": "SCHOOL_CURRICULUM_ALIGNED_EVS_PRACTICE",
                "profile_scope": requested,
                "topics": [],
                "question_types": [],
                "difficulties": [],
                "question_counts": [],
                "question_count": 0,
                "content_note": "An EVS question bank has not yet been imported for this exact board, class, academic session and medium. The current school pilot is CBSE Class 6, 2026-27, English medium.",
            }
        return get_school_evs_options(
            SCHOOL_EVS_CATALOG, SCHOOL_EVS_BANK, SCHOOL_EVS_VALID_QUESTIONS,
            SCHOOL_EVS_QUESTION_ISSUES,
        )

    if education_system == "UNIVERSITY":
        if semester is None or not pathway_code:
            raise HTTPException(status_code=422, detail="A saved college profile with semester and pathway is required to view college EVS options.")
        if semester not in get_available_semesters(CATALOG):
            raise HTTPException(status_code=422, detail="The selected semester is not available in the loaded university profile catalogue.")
        pathway_codes = {item["pathway_code"] for item in get_pathway_options_for_semester(CATALOG, semester)}
        if pathway_code not in pathway_codes:
            raise HTTPException(status_code=422, detail="The selected pathway does not belong to that semester.")
        environment_courses = find_environmental_courses(CATALOG, semester, pathway_code)
        return get_college_evs_options(
            COLLEGE_EVS_VALID_QUESTIONS, COLLEGE_EVS_MANIFEST,
            semester=semester, environmental_courses=environment_courses,
        )

    raise HTTPException(status_code=422, detail="Select a supported school or university education profile.")


@app.post("/api/profile/school")
def create_school_student_profile(payload: SchoolProfileRequest) -> dict[str, Any]:
    profile, errors = build_school_student_profile(
        SCHOOL_BOARD_CATALOG,
        board_code=payload.board_code,
        grade_code=payload.grade_code,
        academic_session=payload.academic_session,
        medium_of_instruction=payload.medium_of_instruction,
        study_stream=payload.study_stream,
        student_name=payload.student_name,
        institution_name=payload.institution_name,
    )
    if errors or profile is None:
        raise HTTPException(status_code=422, detail=errors or ["Could not create school profile."])

    expected = SCHOOL_EVS_CATALOG.get("curriculum", {})
    requested = {
        "board_code": payload.board_code,
        "grade_code": payload.grade_code,
        "academic_session": payload.academic_session,
        "medium_of_instruction": payload.medium_of_instruction,
    }
    is_supported = all(requested[key] == expected.get(key) for key in requested)
    if is_supported:
        coverage = {
            "status": "EVS_AVAILABLE",
            "topic_count": len(SCHOOL_EVS_CATALOG.get("topics", [])),
            "question_count": len(SCHOOL_EVS_VALID_QUESTIONS),
            "catalog_id": SCHOOL_EVS_CATALOG.get("catalog_id"),
            "editorial_review_required": True,
            "message": "An EVS-only topic catalogue and draft practice bank are available for this exact profile.",
        }
        profile.update({
            "evs_catalogue_status": "SOURCE_LINKED_PARTIAL_SCOPE",
            "evs_topic_count": coverage["topic_count"],
            "evs_question_count": coverage["question_count"],
            "evs_catalog_id": coverage["catalog_id"],
        })
    else:
        coverage = {
            "status": "EVS_NOT_IMPORTED",
            "topic_count": 0,
            "question_count": 0,
            "editorial_review_required": False,
            "message": "Your academic profile is saved, but an EVS question bank has not yet been imported for this exact selection.",
        }
    return {"profile": profile, "coverage": coverage}


@app.post("/api/profile")
def create_student_profile(payload: StudentProfileRequest) -> dict[str, Any]:
    profile, errors = build_student_profile(
        catalog=CATALOG,
        semester=payload.semester,
        pathway_code=payload.pathway_code,
        student_name=payload.student_name,
        institution_name=payload.institution_name,
    )
    if errors or profile is None:
        raise HTTPException(status_code=422, detail=errors or ["Could not create profile."])

    return {
        "profile": profile,
        "coverage": {
            "status": "GENERAL_COLLEGE_EVS_AVAILABLE",
            "question_bank_id": COLLEGE_EVS_MANIFEST.get("question_bank_id"),
            "curriculum_alignment": COLLEGE_EVS_MANIFEST.get("curriculum_alignment"),
            "message": "General college-level EVS practice is available; it is not mapped to this university semester syllabus.",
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
    """Create an EVS quiz from the profile-appropriate bank only."""
    if payload.education_system == "SCHOOL":
        expected = SCHOOL_EVS_CATALOG.get("curriculum", {})
        requested = {
            "board_code": payload.board_code,
            "grade_code": payload.grade_code,
            "academic_session": payload.academic_session,
            "medium_of_instruction": payload.medium_of_instruction,
        }
        if not all(requested[key] == expected.get(key) for key in requested):
            raise HTTPException(status_code=404, detail="No EVS question bank is available for that exact school profile.")
        if payload.question_type != "Mixed":
            raise HTTPException(status_code=422, detail="School EVS quizzes currently use mixed question formats.")
        questions = SCHOOL_EVS_VALID_QUESTIONS
        topic = next((item for item in SCHOOL_EVS_CATALOG.get("topics", []) if item.get("topic_id") == payload.topic_id), None)
        bank_id = SCHOOL_EVS_BANK.get("question_bank_id")
        content_notice = SCHOOL_EVS_BANK.get("content_notice")
        profile_context = {
            "education_system": "SCHOOL", "board_code": payload.board_code,
            "grade_code": payload.grade_code, "academic_session": payload.academic_session,
            "medium_of_instruction": payload.medium_of_instruction,
        }
    elif payload.education_system == "UNIVERSITY":
        if payload.semester is None or not payload.pathway_code:
            raise HTTPException(status_code=422, detail="A saved college profile with semester and pathway is required for college EVS quizzes.")
        questions = []
        for raw in COLLEGE_EVS_VALID_QUESTIONS:
            row = raw.copy()
            row["topic_id"] = re.sub(r"[^a-z0-9]+", "-", str(row.get("topic", "")).casefold()).strip("-")
            row["concept"] = row.get("topic")
            row["concept_id"] = row["topic_id"]
            questions.append(row)
        topic = next((item for item in get_college_evs_options(questions, COLLEGE_EVS_MANIFEST)["topics"] if item["topic_id"] == payload.topic_id), None)
        bank_id = COLLEGE_EVS_MANIFEST.get("question_bank_id")
        content_notice = COLLEGE_EVS_MANIFEST.get("content_notice")
        if payload.question_type == "Mixed":
            raise HTTPException(status_code=422, detail="Choose a specific format for college EVS practice.")
        profile_context = {
            "education_system": "UNIVERSITY", "semester": payload.semester,
            "pathway_code": payload.pathway_code,
        }
        if payload.semester not in get_available_semesters(CATALOG):
            raise HTTPException(status_code=422, detail="The selected semester is not available in the loaded university profile catalogue.")
        pathway_codes = {item["pathway_code"] for item in get_pathway_options_for_semester(CATALOG, payload.semester)}
        if payload.pathway_code not in pathway_codes:
            raise HTTPException(status_code=422, detail="The selected pathway does not belong to that semester.")
    else:
        raise HTTPException(status_code=422, detail="Only school and university EVS profiles are supported.")

    if topic is None:
        raise HTTPException(status_code=404, detail="That EVS topic is not available for the selected profile.")
    try:
        selected = select_evs_questions(
            questions, topic_id=payload.topic_id, preferred_difficulty=payload.difficulty,
            count=payload.count, question_type=payload.question_type,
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
            "question_id": question_id,
            "question": question["question"],
            "type": question["type"],
            "difficulty": question["difficulty"],
            "options": question.get("options") or ["True", "False"],
            "topic_id": question.get("topic_id"),
            "topic": question.get("topic"),
            "concept_id": question.get("concept_id"),
            "concept": question.get("concept"),
            "chapter_title": question.get("chapter_title"),
        })

    session_metadata = {
        "mode": "EVS", "bank_id": bank_id, "topic_id": payload.topic_id,
        "topic": topic.get("topic_name") or topic.get("topic"),
        "difficulty": payload.difficulty, "question_type": "Mixed formats" if payload.question_type == "Mixed" else payload.question_type,
        "content_notice": content_notice, **profile_context,
    }
    QUIZ_SESSIONS[quiz_id] = {
        "learner_id": payload.learner_id, **session_metadata,
        "questions": session_questions, "result": None,
    }
    return {
        "quiz_id": quiz_id, **session_metadata,
        "question_count": len(public_questions), "questions": public_questions,
    }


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
