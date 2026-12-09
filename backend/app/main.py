"""FastAPI application for EcoQuiz AI.

Curriculum and question banks remain JSON-backed. Phase 17 adds SQL-backed
parent/educator accounts, guardian-managed learner profiles and quiz analytics.
Anonymous visitor progress and short-lived AI/video state remain process-local.
"""

from __future__ import annotations

import os
import re
import ipaddress
import uuid
import secrets
import hmac
import hashlib
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from fastapi import FastAPI, Header, HTTPException, Query, Request, Response, Depends
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from dotenv import load_dotenv

from src.analytics.performance_service import build_attempt_record, build_performance_summary
from src.ai_generation.evs_ai_service import ai_is_configured, generate_questions
from src.ai_generation.gemini_client import get_gemini_model
from src.ai_generation.draft_store import QuestionDraftStore
from src.chatbot.evs_tutor_service import ask_tutor, clear_tutor_sessions_for_learner
from src.video_recommendation.youtube_service import search_evs_videos, gemini_video_query_is_configured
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
    AccountRegisterRequest,
    AccountLoginRequest,
    AccountEmailRequest,
    AccountTokenRequest,
    PasswordResetRequest,
    CreateManagedStudentRequest,
    CreateClassroomRequest,
    GrantEducatorAccessRequest,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

from src.database import account_store
from src.security.redis_rate_limit import check_redis, enforce_shared_daily_limits, redis_is_configured
from src.notifications.email_service import send_account_action_email, smtp_is_configured

APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
SESSION_COOKIE_NAME = "ecoquiz_session"
SESSION_COOKIE_MAX_AGE = 60 * 60 * 24 * 30
_configured_session_secret = os.getenv("ECOQUIZ_SESSION_SECRET", "").strip()
if APP_ENV in {"production", "prod"} and len(_configured_session_secret) < 48:
    raise RuntimeError(
        "ECOQUIZ_SESSION_SECRET must contain at least 48 characters in production. "
        "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(48))\""
    )
# In development, an ephemeral key is acceptable: restarting the API intentionally
# invalidates anonymous sessions. Production must use a stable secret shared by all workers.
SESSION_SIGNING_KEY = (
    _configured_session_secret.encode("utf-8")
    if _configured_session_secret
    else secrets.token_bytes(48)
)
COOKIE_SAMESITE = os.getenv("ECOQUIZ_COOKIE_SAMESITE", "lax").strip().lower()
if COOKIE_SAMESITE not in {"lax", "strict", "none"}:
    raise RuntimeError("ECOQUIZ_COOKIE_SAMESITE must be lax, strict, or none.")
COOKIE_SECURE = APP_ENV in {"production", "prod"} or COOKIE_SAMESITE == "none"


def _validate_production_host_configuration(hosts: list[str], origins: list[str]) -> None:
    """Require explicit public hostnames and origins that match the host allowlist."""
    if not hosts or "*" in hosts:
        raise RuntimeError("Set ECOQUIZ_ALLOWED_HOSTS to exact public hostnames in production; wildcards are not allowed.")
    hostname_pattern = re.compile(
        r"^(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)(?:\.(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?))*$"
    )
    normalized_hosts: set[str] = set()
    for raw_host in hosts:
        host = raw_host.strip().lower()
        if not host or "/" in host or "://" in host or ":" in host:
            raise RuntimeError("ECOQUIZ_ALLOWED_HOSTS must contain hostnames only, without schemes, ports or paths.")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            if not hostname_pattern.fullmatch(host) or host == "localhost" or host.endswith((".localhost", ".local")):
                raise RuntimeError("Production allowed hosts must be valid public DNS hostnames or globally routable IP addresses.")
        else:
            if not address.is_global:
                raise RuntimeError("Production allowed hosts cannot include private, loopback or link-local IP addresses.")
        normalized_hosts.add(host)

    for origin in origins:
        parsed = urlsplit(origin)
        if parsed.scheme != "https" or not parsed.hostname or parsed.hostname.lower() not in normalized_hosts:
            raise RuntimeError("Every production CORS origin must use HTTPS and its hostname must appear in ECOQUIZ_ALLOWED_HOSTS.")
        if parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
            raise RuntimeError("ECOQUIZ_CORS_ORIGINS values must be origin-only URLs without credentials, paths, query strings or fragments.")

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

@asynccontextmanager
async def lifespan(application: FastAPI):
    """Fail fast when durable production dependencies are missing or unavailable."""
    production = APP_ENV in {"production", "prod"}
    if production:
        _validate_production_host_configuration(allowed_hosts, allowed_origins)
        if not redis_is_configured():
            raise RuntimeError("REDIS_URL is required in production for shared rate limits.")
        if not os.getenv("GEMINI_API_KEY", "").strip():
            raise RuntimeError("GEMINI_API_KEY is required in production for configured AI learning features.")
        if not smtp_is_configured():
            raise RuntimeError("Configure valid SMTP_HOST, SMTP_PORT, SMTP_FROM and HTTPS ECOQUIZ_PUBLIC_URL before production account registration.")
        email_link_host = urlsplit(os.getenv("ECOQUIZ_PUBLIC_URL", "")).hostname
        if not email_link_host or email_link_host.lower() not in allowed_hosts:
            raise RuntimeError("The ECOQUIZ_PUBLIC_URL hostname must be included in ECOQUIZ_ALLOWED_HOSTS.")
        if any(origin.startswith("http://") or "localhost" in origin or "127.0.0.1" in origin for origin in allowed_origins):
            raise RuntimeError("Production CORS origins must use HTTPS public origins; localhost is not allowed.")
    account_store.initialize_database(create_schema=not production)
    if production:
        check_redis()
    yield


app = FastAPI(
    title="EcoQuiz AI API",
    version="1.0.0",
    description="EVS-only learning and assessment API with parent-managed student profiles, educator access and persistent account progress.",
    lifespan=lifespan,
)

_cors_setting = os.getenv(
    "ECOQUIZ_CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
).strip()
allowed_origins = [item.strip() for item in _cors_setting.split(",") if item.strip()]
_allowed_hosts_setting = os.getenv("ECOQUIZ_ALLOWED_HOSTS", "").strip()
allowed_hosts = [item.strip().lower() for item in _allowed_hosts_setting.split(",") if item.strip()]
if "*" in allowed_origins:
    raise RuntimeError("ECOQUIZ_CORS_ORIGINS cannot contain '*' while credentialed sessions are enabled.")
if APP_ENV in {"production", "prod"} and not os.getenv("ECOQUIZ_CORS_ORIGINS", "").strip():
    raise RuntimeError("Set ECOQUIZ_CORS_ORIGINS to the exact frontend origin(s) in production.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Educator-Token"],
)
if APP_ENV in {"production", "prod"}:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)


@app.middleware("http")
async def reject_untrusted_browser_origins(request: Request, call_next):
    """Reject oversized requests and untrusted browser origins before route handling."""
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > 512 * 1024:
                from starlette.responses import JSONResponse
                return JSONResponse(status_code=413, content={"detail": "Request body is too large."})
        except ValueError:
            from starlette.responses import JSONResponse
            return JSONResponse(status_code=400, content={"detail": "Invalid Content-Length header."})

    # Email verification exists, but verifiable parental consent and institutional
    # educator verification are not integrated. Keep learner workflows read-only
    # in production until those independent safeguards are verified.
    if APP_ENV in {"production", "prod"}:
        path = request.url.path
        production_blocked = (
            path == "/api/parent/children" or path.startswith("/api/parent/children/")
            or path.startswith("/api/educator/")
            or path in {"/api/profile", "/api/profile/school", "/api/analytics/summary", "/api/learning/plan"}
            or path == "/api/quiz/evs" or (path.startswith("/api/quiz/") and path.endswith("/submit"))
            or path.startswith("/api/ai/") and path != "/api/ai/status"
            or path == "/api/videos/recommendations"
        )
        if production_blocked:
            from starlette.responses import JSONResponse
            blocked = JSONResponse(
                status_code=503,
                content={"detail": "Learner accounts and learning workflows are disabled in production until email verification, parental consent and educator verification are integrated and independently validated."},
            )
            blocked.headers["Cache-Control"] = "no-store"
            return blocked

    origin = request.headers.get("origin")
    is_mutation = request.method in {"POST", "PUT", "PATCH", "DELETE"}
    production = APP_ENV in {"production", "prod"}
    # Browsers attach Origin to unsafe cross-origin requests. In production require it
    # explicitly so a missing Origin cannot bypass this guard when SameSite=None is used.
    if is_mutation and ((origin and origin not in allowed_origins) or (production and not origin)):
        from starlette.responses import JSONResponse
        detail = "This browser origin is not allowed." if origin else "A trusted browser origin is required for this request."
        blocked = JSONResponse(status_code=403, content={"detail": detail})
        blocked.headers["X-Content-Type-Options"] = "nosniff"
        blocked.headers["X-Frame-Options"] = "DENY"
        blocked.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        blocked.headers["Cache-Control"] = "no-store"
        return blocked
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if APP_ENV in {"production", "prod"}:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response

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
# Process-local counters are layered: a signed browser session cannot be forged by
# choosing a learner_id, and IP/global budgets constrain cookie rotation.
AI_USAGE: dict[tuple[str, str, str], int] = {}
AI_IP_USAGE: dict[tuple[str, str, str], int] = {}
AI_GLOBAL_USAGE: dict[tuple[str, str], int] = {}
VIDEO_QUERY_GLOBAL_DAILY_LIMIT = 80
AI_GENERATION_IP_DAILY_LIMIT = 50
AI_GENERATION_GLOBAL_DAILY_LIMIT = 100
AI_TUTOR_IP_DAILY_LIMIT = 200
AI_TUTOR_GLOBAL_DAILY_LIMIT = 1000
_USAGE_LOCK = threading.Lock()


def _session_signature(session_id: str, issued_at: str) -> str:
    signed_payload = f"{session_id}.{issued_at}".encode("ascii")
    return hmac.new(SESSION_SIGNING_KEY, signed_payload, hashlib.sha256).hexdigest()


def _read_signed_session(token: str | None) -> str | None:
    if not token:
        return None
    parts = token.split(".")
    if len(parts) != 3:
        return None
    session_id, issued_at, supplied_signature = parts
    if not re.fullmatch(r"[0-9a-f]{32}", session_id) or not issued_at.isdigit():
        return None
    issued = int(issued_at)
    now = int(datetime.now(timezone.utc).timestamp())
    if issued > now + 60 or now - issued > SESSION_COOKIE_MAX_AGE:
        return None
    expected_signature = _session_signature(session_id, issued_at)
    if not hmac.compare_digest(supplied_signature, expected_signature):
        return None
    return session_id


AUTH_COOKIE_NAME = account_store.AUTH_COOKIE_NAME
AUTH_COOKIE_MAX_AGE = account_store.AUTH_SESSION_DAYS * 24 * 60 * 60


def _current_account(request: Request) -> dict[str, Any] | None:
    return account_store.get_auth_context(request.cookies.get(AUTH_COOKIE_NAME))


def _require_account(request: Request, *roles: str) -> dict[str, Any]:
    context = _current_account(request)
    if context is None:
        raise HTTPException(status_code=401, detail="Sign in to access this account feature.")
    if roles and context["user"]["role"] not in roles:
        raise HTTPException(status_code=403, detail="Your account role does not permit this action.")
    return context


def _set_auth_cookie(response: Response, raw_token: str) -> None:
    response.set_cookie(
        key=AUTH_COOKIE_NAME, value=raw_token, max_age=AUTH_COOKIE_MAX_AGE,
        httponly=True, secure=COOKIE_SECURE, samesite=COOKIE_SAMESITE, path="/",
    )
    response.headers["Cache-Control"] = "no-store"


def get_learner_id(request: Request, response: Response) -> str:
    """Resolve a pseudonymous learner ID from an HttpOnly, signed cookie.

    This is browser-session isolation, not user authentication. It prevents callers
    from selecting another learner's ID in query strings or JSON request bodies.
    """
    account_context = _current_account(request)
    if account_context and account_context.get("active_student_id"):
        response.headers["Cache-Control"] = "no-store"
        return str(account_context["active_student_id"])
    session_id = _read_signed_session(request.cookies.get(SESSION_COOKIE_NAME))
    if session_id is None:
        session_id = uuid.uuid4().hex
        issued_at = str(int(datetime.now(timezone.utc).timestamp()))
        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=f"{session_id}.{issued_at}.{_session_signature(session_id, issued_at)}",
            max_age=SESSION_COOKIE_MAX_AGE,
            httponly=True,
            secure=COOKIE_SECURE,
            samesite=COOKIE_SAMESITE,
            path="/",
        )
    response.headers["Cache-Control"] = "no-store"
    return session_id


def _request_ip(request: Request) -> str:
    # Do not trust arbitrary X-Forwarded-For headers. Configure Uvicorn's
    # forwarded-allow-ips only for a trusted reverse proxy in production.
    return request.client.host if request.client else "unknown"


def _enforce_ai_daily_limit(
    learner_id: str,
    client_ip: str,
    action: str,
    *,
    learner_limit: int,
    ip_limit: int,
    global_limit: int,
) -> None:
    now = datetime.now(timezone.utc)
    day_key = now.date().isoformat()
    if redis_is_configured():
        # Hash identifiers so Redis key names do not expose learner IDs or IP addresses.
        ttl_seconds = max(60, int((now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp() + 86400 - now.timestamp())) + 60)
        digest = lambda value: hashlib.sha256(value.encode("utf-8")).hexdigest()
        keys = [
            f"ecoquiz:daily:v1:learner:{digest(learner_id)}:{digest(action)}:{day_key}",
            f"ecoquiz:daily:v1:ip:{digest(client_ip)}:{digest(action)}:{day_key}",
            f"ecoquiz:daily:v1:global:{digest(action)}:{day_key}",
        ]
        try:
            rejected_index, current_count = enforce_shared_daily_limits(
                keys, [learner_limit, ip_limit, global_limit], ttl_seconds=ttl_seconds,
            )
        except Exception as exc:
            # Never bypass abuse controls when the shared store is unhealthy.
            raise HTTPException(status_code=503, detail="The shared usage-control service is temporarily unavailable.") from exc
        if rejected_index == 1:
            raise HTTPException(status_code=429, detail=f"Daily {action} limit reached for this browser session ({learner_limit}). Try again tomorrow.")
        if rejected_index == 2:
            raise HTTPException(status_code=429, detail=f"Daily {action} limit reached for this network ({ip_limit}). Try again tomorrow.")
        if rejected_index == 3:
            raise HTTPException(status_code=429, detail=f"EcoQuiz daily {action} budget reached ({global_limit}). Try again tomorrow.")
        return

    learner_key = (learner_id, action, day_key)
    ip_key = (client_ip, action, day_key)
    global_key = (action, day_key)
    with _USAGE_LOCK:
        # Discard stale daily keys so process-local counters do not grow forever.
        for store in (AI_USAGE, AI_IP_USAGE):
            stale = [key for key in store if key[-1] != day_key]
            for key in stale:
                store.pop(key, None)
        stale_global = [key for key in AI_GLOBAL_USAGE if key[-1] != day_key]
        for key in stale_global:
            AI_GLOBAL_USAGE.pop(key, None)
        if AI_USAGE.get(learner_key, 0) >= learner_limit:
            raise HTTPException(status_code=429, detail=f"Daily {action} limit reached for this browser session ({learner_limit}). Try again tomorrow.")
        if AI_IP_USAGE.get(ip_key, 0) >= ip_limit:
            raise HTTPException(status_code=429, detail=f"Daily {action} limit reached for this network ({ip_limit}). Try again tomorrow.")
        if AI_GLOBAL_USAGE.get(global_key, 0) >= global_limit:
            raise HTTPException(status_code=429, detail=f"EcoQuiz daily {action} budget reached ({global_limit}). Try again tomorrow.")
        AI_USAGE[learner_key] = AI_USAGE.get(learner_key, 0) + 1
        AI_IP_USAGE[ip_key] = AI_IP_USAGE.get(ip_key, 0) + 1
        AI_GLOBAL_USAGE[global_key] = AI_GLOBAL_USAGE.get(global_key, 0) + 1


def _enforce_video_query_daily_limits(learner_id: str, client_ip: str) -> None:
    """Limit Gemini phrase generation; YouTube itself is opened as a normal search URL."""
    _enforce_ai_daily_limit(
        learner_id, client_ip, "video search phrase generation",
        learner_limit=8, ip_limit=20, global_limit=VIDEO_QUERY_GLOBAL_DAILY_LIMIT,
    )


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


@app.post("/api/auth/register")
def register_account(payload: AccountRegisterRequest, request: Request) -> dict[str, Any]:
    ip = _request_ip(request)
    _enforce_ai_daily_limit(f"register:{ip}", ip, "account registration", learner_limit=5, ip_limit=5, global_limit=100)
    try:
        user = account_store.register_account(email=payload.email, password=payload.password,
                                              display_name=payload.display_name, role=payload.role)
        if APP_ENV in {"production", "prod"}:
            token = account_store.issue_account_action_token(user_id=user["id"], purpose="VERIFY_EMAIL", ttl_minutes=60)
            send_account_action_email(
                recipient=user["email"], display_name=user["display_name"],
                token=token, purpose="VERIFY_EMAIL",
            )
            return {"user": user, "requires_email_verification": True,
                    "message": "Account created. Check your email for a verification link before signing in."}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"user": user, "requires_email_verification": False, "message": "Account created. Sign in to continue."}


@app.post("/api/auth/verify-email")
def verify_account_email(payload: AccountTokenRequest, request: Request) -> dict[str, Any]:
    ip = _request_ip(request)
    _enforce_ai_daily_limit(f"verify-token:{ip}", ip, "email verification attempt", learner_limit=10, ip_limit=20, global_limit=500)
    if not account_store.verify_account_email_token(payload.token):
        raise HTTPException(status_code=400, detail="This verification link is invalid, expired or already used.")
    return {"verified": True, "message": "Email address verified. You can now sign in."}


@app.post("/api/auth/verify-email/resend")
def resend_account_verification(payload: AccountEmailRequest, request: Request) -> dict[str, str]:
    ip = _request_ip(request)
    _enforce_ai_daily_limit(f"verify-resend:{ip}", ip, "verification email request", learner_limit=5, ip_limit=10, global_limit=200)
    try:
        issued = account_store.issue_account_action_token_for_email(
            email=payload.email, purpose="VERIFY_EMAIL", ttl_minutes=60,
        )
        if issued:
            token, recipient, display_name = issued
            send_account_action_email(recipient=recipient, display_name=display_name, token=token, purpose="VERIFY_EMAIL")
    except RuntimeError:
        # Keep the response identical for existing and unknown accounts.
        pass
    return {"message": "If the account exists and needs verification, a verification email has been sent."}


@app.post("/api/auth/password-reset/request")
def request_password_reset(payload: AccountEmailRequest, request: Request) -> dict[str, str]:
    ip = _request_ip(request)
    _enforce_ai_daily_limit(f"password-reset:{ip}", ip, "password reset request", learner_limit=5, ip_limit=10, global_limit=200)
    try:
        issued = account_store.issue_account_action_token_for_email(
            email=payload.email, purpose="RESET_PASSWORD", ttl_minutes=20,
        )
        if issued:
            token, recipient, display_name = issued
            send_account_action_email(recipient=recipient, display_name=display_name, token=token, purpose="RESET_PASSWORD")
    except RuntimeError:
        # Do not reveal whether a recipient exists or whether delivery was attempted.
        pass
    return {"message": "If the account exists, a password-reset email has been sent."}


@app.post("/api/auth/password-reset/confirm")
def confirm_password_reset(payload: PasswordResetRequest, request: Request, response: Response) -> dict[str, Any]:
    ip = _request_ip(request)
    _enforce_ai_daily_limit(f"password-reset-confirm:{ip}", ip, "password reset confirmation", learner_limit=10, ip_limit=20, global_limit=500)
    try:
        updated = account_store.reset_password_with_token(
            raw_token=payload.token, new_password=payload.new_password,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=400, detail="This password-reset link is invalid, expired or already used.")
    response.delete_cookie(AUTH_COOKIE_NAME, path="/", httponly=True, secure=COOKIE_SECURE, samesite=COOKIE_SAMESITE)
    response.headers["Cache-Control"] = "no-store"
    return {"password_reset": True, "message": "Password updated. Sign in again with your new password."}


@app.post("/api/auth/login")
def login_account(payload: AccountLoginRequest, request: Request, response: Response) -> dict[str, Any]:
    _enforce_ai_daily_limit(f"login:{_request_ip(request)}", _request_ip(request), "account login", learner_limit=12, ip_limit=12, global_limit=500)
    try:
        user, raw_token, _csrf_token = account_store.login_account(email=payload.email, password=payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    _set_auth_cookie(response, raw_token)
    return {"authenticated": True, "user": user, "active_student": None}


@app.get("/api/auth/me")
def account_me(request: Request, response: Response) -> dict[str, Any]:
    context = _current_account(request)
    response.headers["Cache-Control"] = "no-store"
    if context is None:
        return {"authenticated": False, "user": None, "active_student": None, "children": [], "classrooms": []}
    user = context["user"]
    children = account_store.list_children(user["id"]) if user["role"] == "PARENT" else []
    classrooms = account_store.list_classrooms(user["id"]) if user["role"] == "EDUCATOR" else []
    return {"authenticated": True, "user": user, "active_student": context.get("active_student"),
            "children": children, "classrooms": classrooms,
            "consent_notice": "Development learner profiles use a non-verifiable test attestation. Production child profile creation remains disabled pending an approved parental-consent verification provider."}


@app.post("/api/auth/logout")
def logout_account(request: Request, response: Response) -> dict[str, bool]:
    account_store.revoke_session(request.cookies.get(AUTH_COOKIE_NAME))
    response.delete_cookie(AUTH_COOKIE_NAME, path="/", httponly=True, secure=COOKIE_SECURE, samesite=COOKIE_SAMESITE)
    response.headers["Cache-Control"] = "no-store"
    return {"authenticated": False}


@app.post("/api/parent/children")
def parent_create_child(payload: CreateManagedStudentRequest, request: Request) -> dict[str, Any]:
    account = _require_account(request, "PARENT")
    profile_payload = dict(payload.profile)
    try:
        if payload.education_system == "SCHOOL":
            school_request = SchoolProfileRequest.model_validate(profile_payload)
            built = create_school_student_profile(school_request)
        else:
            college_request = StudentProfileRequest.model_validate(profile_payload)
            built = create_student_profile(college_request)
        child = account_store.create_child_profile(
            parent_user_id=account["user"]["id"], display_name=payload.display_name,
            education_system=payload.education_system, profile_data=built["profile"],
            development_attestation=payload.development_attestation,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"child": child, "coverage": built.get("coverage"), "notice": "Development-only consent attestation; not verified parental consent."}


@app.get("/api/parent/children")
def parent_list_children(request: Request) -> dict[str, Any]:
    account = _require_account(request, "PARENT")
    return {"children": account_store.list_children(account["user"]["id"])}


@app.post("/api/parent/children/{student_profile_id}/select")
def parent_select_child(student_profile_id: str, request: Request, response: Response) -> dict[str, Any]:
    account = _require_account(request, "PARENT")
    raw_token = request.cookies.get(AUTH_COOKIE_NAME)
    try:
        child = account_store.select_child(parent_user_id=account["user"]["id"], raw_token=raw_token or "", student_profile_id=student_profile_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    response.headers["Cache-Control"] = "no-store"
    return {"active_student": child}


@app.delete("/api/parent/children/{student_profile_id}")
def parent_delete_child(student_profile_id: str, request: Request, response: Response) -> dict[str, bool]:
    account = _require_account(request, "PARENT")
    try:
        account_store.delete_child(parent_user_id=account["user"]["id"], student_profile_id=student_profile_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    # Remove non-database material associated with this learner as part of erasure.
    AI_DRAFT_STORE.delete_for_learner(student_profile_id)
    clear_tutor_sessions_for_learner(student_profile_id)
    for quiz_id, quiz_session in list(QUIZ_SESSIONS.items()):
        if quiz_session.get("learner_id") == student_profile_id:
            QUIZ_SESSIONS.pop(quiz_id, None)
    QUIZ_ATTEMPTS[:] = [attempt for attempt in QUIZ_ATTEMPTS if attempt.get("learner_id") != student_profile_id]
    response.headers["Cache-Control"] = "no-store"
    return {"deleted": True}


@app.get("/api/parent/children/{student_profile_id}/educator-access")
def parent_list_educator_access(student_profile_id: str, request: Request) -> dict[str, Any]:
    account = _require_account(request, "PARENT")
    try:
        access = account_store.list_child_educator_access(parent_user_id=account["user"]["id"], student_profile_id=student_profile_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"access": access}


@app.post("/api/parent/children/{student_profile_id}/educator-access")
def parent_grant_educator_access(student_profile_id: str, payload: GrantEducatorAccessRequest, request: Request) -> dict[str, Any]:
    account = _require_account(request, "PARENT")
    try:
        result = account_store.grant_educator_access(parent_user_id=account["user"]["id"], student_profile_id=student_profile_id,
                                                      invite_code=payload.invite_code, consent_to_share=payload.consent_to_share)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"access": result, "notice": "The parent/guardian granted this educator access to the learner profile and learning progress."
    }


@app.delete("/api/parent/children/{student_profile_id}/educator-access/{access_id}")
def parent_revoke_educator_access(student_profile_id: str, access_id: str, request: Request) -> dict[str, bool]:
    account = _require_account(request, "PARENT")
    try:
        account_store.revoke_educator_access(parent_user_id=account["user"]["id"], student_profile_id=student_profile_id, access_id=access_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"revoked": True}


@app.post("/api/educator/classrooms")
def educator_create_classroom(payload: CreateClassroomRequest, request: Request) -> dict[str, Any]:
    account = _require_account(request, "EDUCATOR")
    try:
        classroom, invite_code = account_store.create_classroom(educator_user_id=account["user"]["id"], class_name=payload.class_name, school_name=payload.school_name)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    return {"classroom": classroom, "invite_code": invite_code, "notice": "Share this code with a parent/guardian. It is shown only once. Parents must explicitly grant access."
    }


@app.get("/api/educator/classrooms")
def educator_list_classrooms(request: Request) -> dict[str, Any]:
    account = _require_account(request, "EDUCATOR")
    return {"classrooms": account_store.list_classrooms(account["user"]["id"])}


@app.get("/api/educator/classrooms/{classroom_id}/students")
def educator_list_students(classroom_id: str, request: Request) -> dict[str, Any]:
    account = _require_account(request, "EDUCATOR")
    try:
        students = account_store.educator_classroom_students(educator_user_id=account["user"]["id"], classroom_id=classroom_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"students": students}


@app.get("/api/educator/students/{student_profile_id}/progress")
def educator_student_progress(student_profile_id: str, request: Request) -> dict[str, Any]:
    account = _require_account(request, "EDUCATOR")
    try:
        attempts = account_store.educator_student_attempts(educator_user_id=account["user"]["id"], student_profile_id=student_profile_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    return {"student_profile_id": student_profile_id, "performance": build_performance_summary(attempts)}


@app.get("/api/health")
@app.get("/api/health/live")
def health() -> dict[str, str]:
    """Liveness probe: reports that the process can serve HTTP requests."""
    return {"status": "ok", "service": "ecoquiz-api", "version": app.version}


@app.get("/api/health/ready")
def readiness() -> dict[str, Any]:
    """Readiness probe: validate database and shared rate-limit dependencies."""
    dependencies: dict[str, str] = {}
    try:
        account_store.initialize_database(create_schema=False)
        dependencies["database"] = "ok"
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is not ready.") from exc
    if redis_is_configured():
        try:
            check_redis()
            dependencies["rate_limit_store"] = "redis"
        except Exception as exc:
            raise HTTPException(status_code=503, detail="Shared rate-limit store is not ready.") from exc
    elif APP_ENV in {"production", "prod"}:
        raise HTTPException(status_code=503, detail="Shared rate-limit store is not configured.")
    else:
        dependencies["rate_limit_store"] = "process-local-development-only"
    return {"status": "ready", "service": "ecoquiz-api", "version": app.version, "dependencies": dependencies}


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
def create_evs_quiz(payload: CreateEVSQuizRequest, learner_id: str = Depends(get_learner_id)) -> dict[str, Any]:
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
        "learner_id": learner_id, **session_metadata,
        "questions": session_questions, "result": None,
    }
    return {"quiz_id": quiz_id, **session_metadata, "question_count": len(public_questions), "questions": public_questions}


@app.post("/api/quiz", include_in_schema=False)
def retired_generic_quiz() -> dict[str, Any]:
    raise HTTPException(status_code=410, detail="Only profile-specific EVS quizzes are supported. Use /api/quiz/evs.")


@app.post("/api/quiz/{quiz_id}/submit")
def submit_quiz(quiz_id: str, payload: QuizSubmission, learner_id: str = Depends(get_learner_id)) -> dict[str, Any]:
    session = QUIZ_SESSIONS.get(quiz_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Quiz not found or the API session has expired.")
    if session.get("mode") != "EVS":
        raise HTTPException(status_code=410, detail="Only EVS quiz sessions can be submitted.")
    if session.get("learner_id") != learner_id:
        raise HTTPException(status_code=404, detail="Quiz not found for this browser session.")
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
    attempt_record = build_attempt_record(
        learner_id=session.get("learner_id", "anonymous"),
        quiz_id=quiz_id,
        session=session,
        result=result,
    )
    QUIZ_ATTEMPTS.append(attempt_record)
    persisted = account_store.persist_quiz_attempt(student_profile_id=str(session.get("learner_id", "")), attempt_record=attempt_record)
    return {**result, "attempt_recorded": True, "persisted_to_account": persisted}


@app.get("/api/analytics/summary")
def get_analytics_summary(request: Request, learner_id: str = Depends(get_learner_id)) -> dict[str, Any]:
    """Return persistent progress only when the authenticated parent selected this learner."""
    account_context = _current_account(request)
    if account_context and account_context.get("active_student_id") == learner_id:
        summary = build_performance_summary(account_store.get_student_attempts(learner_id))
        summary["storage_mode"] = "DATABASE"
        summary["retention_note"] = "Quiz progress is stored in the account database for this parent-selected learner profile."
        return summary
    learner_attempts = [attempt for attempt in QUIZ_ATTEMPTS if attempt.get("learner_id") == learner_id]
    return build_performance_summary(learner_attempts)


@app.get("/api/ai/status")
def get_ai_status() -> dict[str, Any]:
    return {
        "question_generation_configured": ai_is_configured(),
        "tutor_configured": ai_is_configured(),
        "provider": "Google Gemini API" if ai_is_configured() else None,
        "model": os.getenv("GEMINI_MODEL", "gemini-3.8-flash") if ai_is_configured() else None,
        "gemini_video_query_configured": gemini_video_query_is_configured(),
        "gemini_video_query_model": os.getenv("GEMINI_MODEL", "gemini-3.8-flash") if gemini_video_query_is_configured() else None,
        "video_search_mode": "GEMINI_QUERY_TO_YOUTUBE_SEARCH",
        "youtube_data_api_required": False,
        "draft_storage": "JSON_FILE",
        "educator_review_configured": bool(os.getenv("EDUCATOR_REVIEW_TOKEN", "").strip()),
        "note": "AI output is draft-only and requires educator/reviewer approval before manual export into an active question bank.",
    }


@app.post("/api/ai/questions/generate")
def generate_evs_question_draft(payload: GenerateEVSQuestionsRequest, request: Request, learner_id: str = Depends(get_learner_id)) -> dict[str, Any]:
    if not ai_is_configured():
        raise HTTPException(status_code=503, detail="AI is not configured. Add GEMINI_API_KEY to .env and restart the backend.")
    context = _resolve_evs_ai_context(payload)
    policy = context["stage_policy"]
    if payload.difficulty not in policy["allowed_difficulties"]:
        raise HTTPException(status_code=422, detail=f"{payload.difficulty} difficulty is not available for {policy['label']}.")
    _enforce_ai_daily_limit(learner_id, _request_ip(request), "question generation", learner_limit=10, ip_limit=AI_GENERATION_IP_DAILY_LIMIT, global_limit=AI_GENERATION_GLOBAL_DAILY_LIMIT)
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
        draft_id=draft_id, learner_id=learner_id, context=context,
        questions=questions, generation={"difficulty": payload.difficulty, "question_type": payload.question_type, "count": payload.count, "provider": "Google Gemini API", "model": get_gemini_model()},
    )
    return {"draft": row, "review_notice": "AI-generated questions are unapproved drafts. They have not been added to the active EVS question bank."}


@app.get("/api/ai/question-drafts")
def list_evs_question_drafts(
    status: str | None = Query(default=None, pattern="^(PENDING_REVIEW|PARTIALLY_REVIEWED|REVIEWED|APPROVED_FOR_MANUAL_EXPORT)$"),
    learner_id: str = Depends(get_learner_id),
) -> dict[str, Any]:
    return {"drafts": AI_DRAFT_STORE.list_for_learner(learner_id, status=status), "storage_mode": "JSON_FILE"}


def _require_educator_reviewer(token: str | None) -> None:
    expected = os.getenv("EDUCATOR_REVIEW_TOKEN", "").strip()
    if not expected:
        raise HTTPException(status_code=503, detail="Educator review is not configured. Set EDUCATOR_REVIEW_TOKEN on the backend.")
    if not token or not secrets.compare_digest(token, expected):
        raise HTTPException(status_code=403, detail="A valid educator review token is required.")


@app.get("/api/ai/question-drafts/review-queue")
def get_educator_review_queue(
    response: Response,
    x_educator_token: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_educator_reviewer(x_educator_token)
    response.headers["Cache-Control"] = "no-store"
    return {"drafts": AI_DRAFT_STORE.list_pending_for_review(), "storage_mode": "JSON_FILE"}


@app.post("/api/ai/question-drafts/{draft_id}/{question_id}/review")
def review_evs_question_draft(
    draft_id: str,
    question_id: str,
    payload: ReviewGeneratedQuestionRequest,
    response: Response,
    x_educator_token: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_educator_reviewer(x_educator_token)
    response.headers["Cache-Control"] = "no-store"
    row = AI_DRAFT_STORE.review_question(
        draft_id=draft_id, question_id=question_id,
        decision=payload.decision, reviewer_note=payload.reviewer_note,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Draft question not found.")
    return {"draft": row, "active_bank_updated": False, "note": "Educator review is recorded. Approved questions remain separate from active quiz banks until a controlled manual export is performed."}


@app.get("/api/educator/question-drafts/review-queue")
def educator_question_draft_queue(request: Request, response: Response) -> dict[str, Any]:
    _require_account(request, "EDUCATOR")
    response.headers["Cache-Control"] = "no-store"
    return {"drafts": AI_DRAFT_STORE.list_pending_for_review(), "storage_mode": "JSON_FILE"}


@app.post("/api/educator/question-drafts/{draft_id}/{question_id}/review")
def educator_review_question_draft(
    draft_id: str, question_id: str, payload: ReviewGeneratedQuestionRequest,
    request: Request, response: Response,
) -> dict[str, Any]:
    account = _require_account(request, "EDUCATOR")
    response.headers["Cache-Control"] = "no-store"
    row = AI_DRAFT_STORE.review_question(
        draft_id=draft_id, question_id=question_id, decision=payload.decision,
        reviewer_note=payload.reviewer_note,
        reviewed_by=f"EDUCATOR_ACCOUNT:{account['user']['id']}",
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Draft question not found.")
    return {"draft": row, "reviewed_by": account["user"]["id"], "active_bank_updated": False,
            "note": "Educator review is recorded. Approved questions remain separate from active quiz banks until controlled manual export."}


@app.post("/api/ai/tutor/chat")
def chat_with_evs_tutor(payload: EVSTutorRequest, request: Request, learner_id: str = Depends(get_learner_id)) -> dict[str, Any]:
    if not ai_is_configured():
        raise HTTPException(status_code=503, detail="AI tutor is not configured. Add GEMINI_API_KEY to .env and restart the backend.")
    context = _resolve_evs_ai_context(payload)
    _enforce_ai_daily_limit(learner_id, _request_ip(request), "tutor messages", learner_limit=50, ip_limit=AI_TUTOR_IP_DAILY_LIMIT, global_limit=AI_TUTOR_GLOBAL_DAILY_LIMIT)
    try:
        return ask_tutor(
            learner_id=learner_id, session_id=payload.session_id,
            context=context, message=payload.message,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/videos/recommendations")
def get_evs_video_recommendations(payload: EVSProfileContextRequest, request: Request, learner_id: str = Depends(get_learner_id)) -> dict[str, Any]:
    context = _resolve_evs_ai_context(payload)
    topic = context["topic"]
    topic_name = topic.get("topic_name") or topic.get("topic") or "Environmental Studies"
    concepts = [item.get("concept_name") for item in topic.get("concepts", []) if item.get("concept_name")]
    query_topic = f"{topic_name} {' '.join(concepts[:3])}".strip()
    stage = context["stage_policy"]["learner_stage"]
    _enforce_video_query_daily_limits(learner_id, _request_ip(request))
    try:
        result = search_evs_videos(
            query_topic,
            learner_stage=stage,
            profile_scope=context.get("profile_scope", {}),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {**result, "topic_id": payload.topic_id, "learner_stage": stage, "profile_scope": context["profile_scope"]}


@app.get("/api/learning/plan")
def get_personalized_learning_plan(
    request: Request,
    learner_stage: str | None = Query(default=None, pattern="^(EARLY_FOUNDATION|FOUNDATION|MIDDLE|SECONDARY|SENIOR_SECONDARY|COLLEGE)$"),
    learner_id: str = Depends(get_learner_id),
) -> dict[str, Any]:
    from src.analytics.learning_plan_service import build_personalized_learning_plan
    account_context = _current_account(request)
    if account_context and account_context.get("active_student_id") == learner_id:
        attempts = account_store.get_student_attempts(learner_id)
        result = build_personalized_learning_plan(attempts, learner_stage=learner_stage)
        result["storage_mode"] = "DATABASE"
        return result
    learner_attempts = [attempt for attempt in QUIZ_ATTEMPTS if attempt.get("learner_id") == learner_id]
    return build_personalized_learning_plan(learner_attempts, learner_stage=learner_stage)
