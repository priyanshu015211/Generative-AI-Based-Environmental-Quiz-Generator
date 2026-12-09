"""FastAPI application for EcoQuiz AI.

The current version reads curriculum and quiz content from local JSON files.
It intentionally has no SQL or persistent server-side student storage.
"""

from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from src.question_bank import get_quiz, load_questions
from src.analytics.performance_service import build_attempt_record, build_performance_summary
from src.curriculum.question_bank_service import (
    get_question_bank_options,
    load_curriculum_question_bank,
    select_curriculum_questions,
    validate_curriculum_question_bank,
)
from src.curriculum.school_curriculum_service import (
    get_school_curriculum_catalog,
    load_school_curriculum_catalog,
    summarise_school_curriculum,
)
from src.curriculum.syllabus_service import (
    annotate_courses_with_syllabus,
    get_course_syllabus,
    get_withheld_course_reason,
    load_syllabus_catalog,
)
from src.student_profile import (
    build_student_profile,
    build_school_student_profile,
    get_school_profile_options,
    load_school_board_catalog,
    get_available_semesters,
    get_courses_for_profile,
    get_pathway_options_for_semester,
    load_curriculum_catalog,
)
from src.validator import validate_questions

from .schemas import (
    CreateCurriculumQuizRequest,
    CreateQuizRequest,
    QuizSubmission,
    StudentProfileRequest,
    SchoolProfileRequest,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CATALOG_PATH = (
    PROJECT_ROOT / "data" / "curricula" / "college" / "vtu" / "be_aiml_2025.json"
)
SYLLABUS_PATH = (
    PROJECT_ROOT / "data" / "syllabi" / "college" / "vtu" / "be_aiml_2025_semester_4.json"
)
SCHOOL_BOARD_CATALOG_PATH = (
    PROJECT_ROOT / "data" / "curricula" / "schools" / "board_catalog.json"
)
SCHOOL_CURRICULUM_CATALOG_PATH = (
    PROJECT_ROOT / "data" / "curricula" / "schools" / "cbse" / "class_06_2026_27_english.json"
)
CURRICULUM_QUESTION_BANK_PATH = (
    PROJECT_ROOT / "data" / "question_banks" / "vtu_be_aiml_2025_sem4.json"
)

app = FastAPI(
    title="EcoQuiz AI API",
    version="0.8.0",
    description="API for school and college pathway profiles, VTU curriculum discovery, mapped practice questions, quizzes, and session analytics.",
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
SCHOOL_CURRICULUM_CATALOG: dict[str, Any] = load_school_curriculum_catalog(
    SCHOOL_CURRICULUM_CATALOG_PATH
)
SYLLABUS_CATALOG: dict[str, Any] = load_syllabus_catalog(SYLLABUS_PATH)
CURRICULUM_QUESTION_BANK: dict[str, Any] = load_curriculum_question_bank(
    CURRICULUM_QUESTION_BANK_PATH
)
CURRICULUM_VALID_QUESTIONS, CURRICULUM_QUESTION_BANK_ISSUES = validate_curriculum_question_bank(
    CURRICULUM_QUESTION_BANK, SYLLABUS_CATALOG, CATALOG
)
RAW_QUESTIONS = load_questions()
VALID_QUESTIONS, QUESTION_VALIDATION_ISSUES = validate_questions(
    [question.copy() for question in RAW_QUESTIONS]
)

# Quiz attempts are deliberately in-memory for this no-database milestone.
# Restarting the API clears active attempts; progress is not persisted.
QUIZ_SESSIONS: dict[str, dict[str, Any]] = {}
QUIZ_ATTEMPTS: list[dict[str, Any]] = []


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ecoquiz-api", "version": app.version}


@app.get("/api/curriculum")
def get_curriculum() -> dict[str, Any]:
    """Return the verified VTU AIML catalogue coverage used by profile setup."""
    semesters = []
    for semester in get_available_semesters(CATALOG):
        pathways = get_pathway_options_for_semester(CATALOG, semester)
        semesters.append(
            {
                "semester": semester,
                "label": f"Semester {semester}",
                "pathways": pathways,
                "course_counts": {
                    pathway["pathway_code"]: len(
                        get_courses_for_profile(CATALOG, semester, pathway["pathway_code"])
                    )
                    for pathway in pathways
                },
            }
        )

    return {
        "catalog_schema_version": CATALOG.get("catalog_schema_version"),
        "program": CATALOG.get("program", {}),
        "curriculum": CATALOG.get("curriculum", {}),
        "source": CATALOG.get("source", {}),
        "semesters": semesters,
        "detailed_syllabus_coverage": {
            "available_semesters": sorted(
                {
                    int(course["semester"])
                    for course in SYLLABUS_CATALOG.get("courses", [])
                    if isinstance(course, dict)
                    and course.get("verification_status") == "VERIFIED"
                    and isinstance(course.get("modules"), list)
                    and len(course.get("modules", [])) > 0
                    and isinstance(course.get("semester"), int)
                }
            ),
            "available_course_codes": [
                course.get("course_code")
                for course in SYLLABUS_CATALOG.get("courses", [])
                if isinstance(course, dict)
                and course.get("verification_status") == "VERIFIED"
                and isinstance(course.get("modules"), list)
                and len(course.get("modules", [])) > 0
                and course.get("course_code")
            ],
            "withheld_course_codes": [
                course.get("course_code")
                for course in SYLLABUS_CATALOG.get("withheld_course_records", [])
                if isinstance(course, dict) and course.get("course_code")
            ],
            "coverage_notes": SYLLABUS_CATALOG.get("coverage_notes", {}),
        },
        "coverage_note": (
            "Course-level scheme data is available for semesters III–VIII. "
            "Detailed module topics are currently available only for selected verified "
            "Semester IV courses. First-year semesters are not included."
        ),
    }


@app.get("/api/curriculum/semesters/{semester}/courses")
def get_semester_courses(semester: int, pathway_code: str = "COMMON") -> dict[str, Any]:
    available = get_available_semesters(CATALOG)
    if semester not in available:
        raise HTTPException(
            status_code=404,
            detail="That semester is not included in the currently loaded verified catalogue.",
        )

    pathway_codes = {
        item["pathway_code"]
        for item in get_pathway_options_for_semester(CATALOG, semester)
    }
    if pathway_code not in pathway_codes:
        raise HTTPException(
            status_code=422,
            detail=f"Pathway {pathway_code!r} is not available for Semester {semester}.",
        )

    courses = get_courses_for_profile(CATALOG, semester, pathway_code)
    courses_with_syllabus = annotate_courses_with_syllabus(courses, SYLLABUS_CATALOG)
    return {
        "semester": semester,
        "pathway_code": pathway_code,
        "course_count": len(courses_with_syllabus),
        "courses": courses_with_syllabus,
    }


@app.get("/api/curriculum/semesters/{semester}/courses/{course_code}/syllabus")
def get_course_syllabus_endpoint(
    semester: int, course_code: str, pathway_code: str = "COMMON"
) -> dict[str, Any]:
    """Return verified module topics only when the course belongs to the selection."""
    available = get_available_semesters(CATALOG)
    if semester not in available:
        raise HTTPException(status_code=404, detail="That semester is not included in the loaded curriculum catalogue.")

    pathway_codes = {
        item["pathway_code"]
        for item in get_pathway_options_for_semester(CATALOG, semester)
    }
    if pathway_code not in pathway_codes:
        raise HTTPException(
            status_code=422,
            detail=f"Pathway {pathway_code!r} is not available for Semester {semester}.",
        )

    selected_courses = get_courses_for_profile(CATALOG, semester, pathway_code)
    selected_course = next(
        (item for item in selected_courses if item.get("course_code") == course_code),
        None,
    )
    if selected_course is None:
        raise HTTPException(
            status_code=404,
            detail="That course is not part of the selected semester and pathway.",
        )

    syllabus = get_course_syllabus(SYLLABUS_CATALOG, course_code)
    if syllabus is None:
        reason = get_withheld_course_reason(SYLLABUS_CATALOG, course_code)
        raise HTTPException(
            status_code=409 if reason else 404,
            detail=reason or "Detailed syllabus modules have not been imported for this course yet.",
        )

    # Cross-check the syllabus metadata against the course-level scheme record.
    if (
        syllabus.get("semester") != semester
        or syllabus.get("pathway_code") != pathway_code
        or syllabus.get("course_title") != selected_course.get("course_title")
    ):
        raise HTTPException(
            status_code=409,
            detail="The detailed syllabus metadata does not match the selected scheme course record.",
        )

    return {
        "semester": semester,
        "pathway_code": pathway_code,
        "course": selected_course,
        "syllabus": syllabus,
        "source": SYLLABUS_CATALOG.get("source", {}),
    }


@app.get("/api/education/options")
def get_education_options() -> dict[str, Any]:
    """Return school board options and exact imported catalogue scopes."""
    school_options = get_school_profile_options(SCHOOL_BOARD_CATALOG)
    school_options["loaded_reference_catalogues"] = [
        {
            **summarise_school_curriculum(SCHOOL_CURRICULUM_CATALOG),
            "board_code": SCHOOL_CURRICULUM_CATALOG.get("curriculum", {}).get("board_code"),
            "grade_code": SCHOOL_CURRICULUM_CATALOG.get("curriculum", {}).get("grade_code"),
            "academic_session": SCHOOL_CURRICULUM_CATALOG.get("curriculum", {}).get("academic_session"),
            "medium_of_instruction": SCHOOL_CURRICULUM_CATALOG.get("curriculum", {}).get("medium_of_instruction"),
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
            "scope_note": "The college catalogue currently contains VTU B.E. AIML course-level data for semesters III-VIII.",
        },
    }


@app.get("/api/school-curriculum")
def get_school_curriculum_endpoint(
    board_code: str = Query(min_length=2, max_length=30),
    grade_code: str = Query(min_length=3, max_length=20),
    academic_session: str = Query(min_length=7, max_length=7),
    medium_of_instruction: str = Query(min_length=1, max_length=60),
) -> dict[str, Any]:
    """Return only the exact school curriculum catalogue currently imported."""
    catalogue = get_school_curriculum_catalog(
        SCHOOL_CURRICULUM_CATALOG,
        board_code=board_code,
        grade_code=grade_code,
        academic_session=academic_session,
        medium_of_instruction=medium_of_instruction,
    )
    if catalogue is None:
        raise HTTPException(
            status_code=404,
            detail=(
                "No verified school curriculum reference catalogue is available for this exact "
                "board, class, academic session, and medium. The current pilot is CBSE Class 6, "
                "2026-27, English medium."
            ),
        )
    return catalogue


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

    catalogue = get_school_curriculum_catalog(
        SCHOOL_CURRICULUM_CATALOG,
        board_code=payload.board_code,
        grade_code=payload.grade_code,
        academic_session=payload.academic_session,
        medium_of_instruction=payload.medium_of_instruction,
    )
    if catalogue is None:
        return {
            "profile": profile,
            "subjects": [],
            "coverage": {
                "status": "NOT_IMPORTED",
                "subject_count": 0,
                "chapter_count": 0,
                "question_bank_status": "NOT_IMPORTED",
                "message": "Your school profile is saved, but this exact board/class/session/medium catalogue has not been imported yet.",
            },
        }

    coverage = summarise_school_curriculum(catalogue)
    profile.update(
        {
            "curriculum_status": "PARTIALLY_IMPORTED",
            "subject_catalogue_status": "PARTIALLY_IMPORTED",
            "subject_count": coverage["subject_count"],
            "course_count": coverage["subject_count"],
            "curriculum_catalog_id": catalogue.get("catalog_id"),
            "verification_status": "SOURCE_LINKED_PARTIAL_SCOPE",
        }
    )
    subjects = [
        {
            "subject_code": subject.get("subject_code"),
            "subject_name": subject.get("subject_name"),
            "textbook_title": subject.get("textbook_title"),
            "record_status": subject.get("record_status"),
            "chapter_count": len(subject.get("chapters", [])),
            "chapter_index_complete": subject.get("chapter_index_complete", False),
        }
        for subject in catalogue.get("subjects", [])
    ]
    return {"profile": profile, "subjects": subjects, "coverage": coverage}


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

    courses = get_courses_for_profile(
        CATALOG, payload.semester, profile["pathway_code"]
    )
    courses = annotate_courses_with_syllabus(courses, SYLLABUS_CATALOG)
    return {"profile": profile, "courses": courses}


@app.get("/api/quiz/options")
def get_quiz_options() -> dict[str, Any]:
    topics = sorted({question["topic"] for question in VALID_QUESTIONS})
    formats = ["MCQ", "True/False", "Scenario-based"]
    difficulties = ["Easy", "Medium", "Hard"]
    topic_format_counts = {
        topic: {
            question_type: sum(
                1
                for question in VALID_QUESTIONS
                if question["topic"] == topic and question["type"] == question_type
            )
            for question_type in formats
        }
        for topic in topics
    }
    return {
        "topics": topics,
        "question_types": formats,
        "difficulties": difficulties,
        "question_counts": [3, 4, 5],
        "topic_format_counts": topic_format_counts,
        "validation_issues_filtered": QUESTION_VALIDATION_ISSUES,
        "content_note": (
            "These are prepared environmental practice questions. They are not yet mapped "
            "to the VTU AIML course catalogue."
        ),
    }


@app.get("/api/question-bank/options")
def get_curriculum_question_bank_options() -> dict[str, Any]:
    """Return courses and modules that have validated curriculum-linked questions."""
    return {
        **get_question_bank_options(CURRICULUM_VALID_QUESTIONS, CURRICULUM_QUESTION_BANK),
        "validation_issues_filtered": len(CURRICULUM_QUESTION_BANK_ISSUES),
    }


@app.post("/api/quiz/curriculum")
def create_curriculum_quiz(payload: CreateCurriculumQuizRequest) -> dict[str, Any]:
    """Create a mixed-format quiz from syllabus-mapped practice questions."""
    options = get_question_bank_options(CURRICULUM_VALID_QUESTIONS, CURRICULUM_QUESTION_BANK)
    selected_course = next(
        (course for course in options["courses"] if course["course_code"] == payload.course_code),
        None,
    )
    if selected_course is None:
        raise HTTPException(
            status_code=404,
            detail="No validated curriculum questions are available for that course.",
        )

    if payload.module_number is not None:
        selected_module = next(
            (module for module in selected_course["modules"] if module["module_number"] == payload.module_number),
            None,
        )
        if selected_module is None:
            raise HTTPException(status_code=404, detail="That module has no validated mapped questions.")
        if payload.count not in selected_module["available_counts"]:
            raise HTTPException(
                status_code=422,
                detail="A module-specific quiz currently supports exactly 3 questions.",
            )
    elif payload.count not in selected_course["available_counts"]:
        raise HTTPException(status_code=422, detail="That question count is not available for this course.")

    try:
        selected = select_curriculum_questions(
            CURRICULUM_VALID_QUESTIONS,
            course_code=payload.course_code,
            module_number=payload.module_number,
            preferred_difficulty=payload.difficulty,
            count=payload.count,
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
        public_questions.append(
            {
                "question_id": question_id,
                "question": question["question"],
                "type": question["type"],
                "difficulty": question["difficulty"],
                "options": question.get("options") or ["True", "False"],
                "course_code": question["course_code"],
                "module_number": question["module_number"],
                "module_title": question["module_title"],
                "concept": question["concept"],
            }
        )

    module_title = None
    if payload.module_number is not None:
        module_title = next(
            item["module_title"]
            for item in selected_course["modules"]
            if item["module_number"] == payload.module_number
        )

    session_metadata = {
        "mode": "CURRICULUM",
        "topic": selected_course["course_title"],
        "course_code": selected_course["course_code"],
        "course_title": selected_course["course_title"],
        "semester": selected_course["semester"],
        "pathway_code": selected_course["pathway_code"],
        "module_number": payload.module_number,
        "module_title": module_title,
        "difficulty": payload.difficulty,
        "question_type": "Mixed formats",
        "content_notice": CURRICULUM_QUESTION_BANK.get("content_notice"),
    }
    QUIZ_SESSIONS[quiz_id] = {
        "learner_id": payload.learner_id,
        **session_metadata,
        "questions": session_questions,
        "result": None,
    }

    return {
        "quiz_id": quiz_id,
        **session_metadata,
        "question_count": len(public_questions),
        "questions": public_questions,
    }


@app.post("/api/quiz")
def create_quiz(payload: CreateQuizRequest) -> dict[str, Any]:
    valid_topics = {question["topic"] for question in VALID_QUESTIONS}
    if payload.topic not in valid_topics:
        raise HTTPException(status_code=422, detail="Choose a topic from the available question bank.")

    selected = get_quiz(
        topic=payload.topic,
        preferred_level=payload.difficulty,
        count=payload.count,
        questions=VALID_QUESTIONS,
        question_type=payload.question_type,
    )
    if len(selected) != payload.count:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Only {len(selected)} valid questions are available for this topic and format. "
                "Choose a different format or topic."
            ),
        )

    quiz_id = str(uuid.uuid4())
    session_questions = []
    public_questions = []
    for question in selected:
        question_id = str(uuid.uuid4())
        stored = {**question, "question_id": question_id}
        session_questions.append(stored)
        public_questions.append(
            {
                "question_id": question_id,
                "question": question["question"],
                "type": question["type"],
                "difficulty": question["difficulty"],
                "options": question.get("options") or ["True", "False"],
            }
        )

    QUIZ_SESSIONS[quiz_id] = {
        "mode": "GENERAL",
        "learner_id": payload.learner_id,
        "topic": payload.topic,
        "difficulty": payload.difficulty,
        "question_type": payload.question_type,
        "questions": session_questions,
        "result": None,
    }

    return {
        "quiz_id": quiz_id,
        "topic": payload.topic,
        "difficulty": payload.difficulty,
        "question_type": payload.question_type,
        "question_count": len(public_questions),
        "questions": public_questions,
    }


@app.post("/api/quiz/{quiz_id}/submit")
def submit_quiz(quiz_id: str, payload: QuizSubmission) -> dict[str, Any]:
    session = QUIZ_SESSIONS.get(quiz_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Quiz not found or the API session has expired.")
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
            }
        )

    total = len(session["questions"])
    result = {
        "quiz_id": quiz_id,
        "topic": session["topic"],
        "difficulty": session["difficulty"],
        "question_type": session["question_type"],
        "mode": session.get("mode", "GENERAL"),
        "course_code": session.get("course_code"),
        "course_title": session.get("course_title"),
        "semester": session.get("semester"),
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
