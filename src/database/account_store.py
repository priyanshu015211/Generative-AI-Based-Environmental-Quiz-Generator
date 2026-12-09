"""SQLAlchemy-backed accounts, guardian-managed learner profiles and progress.

Children do not receive direct login credentials in this MVP. A parent account
creates a minimal learner profile and controls access. Development-only parental
attestation is explicitly not a verifiable consent mechanism and is disabled in
production until an approved verification provider is integrated.
"""
from __future__ import annotations

import hashlib
import os
import re
import secrets
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from sqlalchemy import (
    JSON, Boolean, DateTime, ForeignKey, Index, Integer, String, Text,
    UniqueConstraint, create_engine, select,
)
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    pass


class UserAccount(Base):
    __tablename__ = "user_accounts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("user_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    active_student_profile_id: Mapped[str | None] = mapped_column(ForeignKey("student_profiles.id", ondelete="SET NULL"), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class StudentProfile(Base):
    __tablename__ = "student_profiles"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    parent_user_id: Mapped[str] = mapped_column(ForeignKey("user_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    education_system: Mapped[str] = mapped_column(String(20), nullable=False)
    profile_data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    consent_status: Mapped[str] = mapped_column(String(40), nullable=False, default="PENDING_VERIFICATION")
    consent_method: Mapped[str | None] = mapped_column(String(50), nullable=True)
    consent_granted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)


class EducatorClassroom(Base):
    __tablename__ = "educator_classrooms"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    educator_user_id: Mapped[str] = mapped_column(ForeignKey("user_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    class_name: Mapped[str] = mapped_column(String(100), nullable=False)
    school_name: Mapped[str] = mapped_column(String(180), nullable=False, default="")
    invite_code_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    invite_code_hint: Mapped[str] = mapped_column(String(8), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class EducatorStudentAccess(Base):
    __tablename__ = "educator_student_access"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    classroom_id: Mapped[str] = mapped_column(ForeignKey("educator_classrooms.id", ondelete="CASCADE"), nullable=False, index=True)
    educator_user_id: Mapped[str] = mapped_column(ForeignKey("user_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    student_profile_id: Mapped[str] = mapped_column(ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    granted_by_parent_user_id: Mapped[str] = mapped_column(ForeignKey("user_accounts.id", ondelete="CASCADE"), nullable=False)
    consent_scope: Mapped[str] = mapped_column(String(60), nullable=False, default="PROFILE_AND_LEARNING_PROGRESS")
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (UniqueConstraint("classroom_id", "student_profile_id", name="uq_classroom_student"),)


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    quiz_id: Mapped[str] = mapped_column(String(80), nullable=False, unique=True, index=True)
    student_profile_id: Mapped[str] = mapped_column(ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    total: Mapped[int] = mapped_column(Integer, nullable=False)
    accuracy: Mapped[float] = mapped_column(nullable=False)
    topic: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    education_system: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    result_data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)


class ConsentAudit(Base):
    __tablename__ = "consent_audit"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_profile_id: Mapped[str] = mapped_column(ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_user_id: Mapped[str] = mapped_column(ForeignKey("user_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class AccountActionToken(Base):
    __tablename__ = "account_action_tokens"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("user_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


EngineSingleton: Engine | None = None
SessionFactory: sessionmaker | None = None
_ENGINE_URL: str | None = None
_PASSWORD_HASHER = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2, hash_len=32, salt_len=16, type=Type.ID)
AUTH_SESSION_DAYS = 14
AUTH_COOKIE_NAME = "ecoquiz_auth"


def _database_url() -> str:
    configured = os.getenv("DATABASE_URL", "").strip()
    app_env = os.getenv("APP_ENV", "development").strip().lower()
    if not configured:
        if app_env in {"production", "prod"}:
            raise RuntimeError("DATABASE_URL must point to the production MySQL database.")
        Path("data").mkdir(exist_ok=True)
        return "sqlite:///./data/ecoquiz_dev.db"
    if configured.startswith("mysql://"):
        configured = configured.replace("mysql://", "mysql+pymysql://", 1)
    if app_env in {"production", "prod"} and not configured.startswith("mysql+pymysql://"):
        raise RuntimeError("Production DATABASE_URL must use the MySQL PyMySQL driver; SQLite is development-only.")
    return configured


def get_engine() -> Engine:
    global EngineSingleton, SessionFactory, _ENGINE_URL
    url = _database_url()
    if EngineSingleton is not None and _ENGINE_URL == url:
        return EngineSingleton
    if EngineSingleton is not None:
        EngineSingleton.dispose()
    kwargs: dict[str, Any] = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if ":memory:" in url:
            kwargs["poolclass"] = StaticPool
    EngineSingleton = create_engine(url, **kwargs)
    SessionFactory = sessionmaker(bind=EngineSingleton, autoflush=False, expire_on_commit=False)
    _ENGINE_URL = url
    return EngineSingleton


@contextmanager
def session_scope() -> Iterator[Any]:
    get_engine()
    assert SessionFactory is not None
    session = SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def initialize_database(*, create_schema: bool = True) -> None:
    engine = get_engine()
    if create_schema:
        Base.metadata.create_all(engine)
    else:
        from sqlalchemy import inspect, text
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        required = {"user_accounts", "auth_sessions", "student_profiles", "quiz_attempts", "educator_classrooms", "educator_student_access", "consent_audit", "account_action_tokens"}
        missing = required - set(inspect(engine).get_table_names())
        if missing:
            raise RuntimeError(f"Database schema is incomplete. Run `python -m backend.app.migrate`. Missing: {', '.join(sorted(missing))}")


def configure_database_for_tests(url: str = "sqlite+pysqlite:///:memory:") -> None:
    global EngineSingleton, SessionFactory, _ENGINE_URL
    if EngineSingleton is not None:
        EngineSingleton.dispose()
    EngineSingleton = None
    SessionFactory = None
    _ENGINE_URL = None
    os.environ["DATABASE_URL"] = url
    initialize_database(create_schema=True)


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _user_dict(user: UserAccount) -> dict[str, Any]:
    return {"id": user.id, "email": user.email, "display_name": user.display_name, "role": user.role, "created_at": user.created_at.isoformat()}


def hash_password(password: str) -> str:
    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")
    return _PASSWORD_HASHER.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _PASSWORD_HASHER.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def register_account(*, email: str, password: str, display_name: str, role: str) -> dict[str, Any]:
    normalized_email = email.strip().lower()
    if role not in {"PARENT", "EDUCATOR"}:
        raise ValueError("Choose Parent/Guardian or Educator. Student logins are not provided for child profiles in this version.")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", normalized_email):
        raise ValueError("Enter a valid email address.")
    if not display_name.strip() or len(display_name.strip()) > 100:
        raise ValueError("Display name must contain 1–100 characters.")
    password_hash = hash_password(password)
    app_env = os.getenv("APP_ENV", "development").strip().lower()
    try:
        with session_scope() as db:
            existing = db.scalar(select(UserAccount).where(UserAccount.email == normalized_email))
            if existing:
                raise ValueError("An account with this email address already exists.")
            user = UserAccount(email=normalized_email, password_hash=password_hash, display_name=display_name.strip(), role=role,
                               email_verified_at=datetime.now(timezone.utc) if app_env not in {"production", "prod"} else None)
            db.add(user)
            db.flush()
            return _user_dict(user)
    except IntegrityError as exc:
        # A concurrent registration may pass the pre-check but lose the unique-index race.
        raise ValueError("An account with this email address already exists.") from exc


def login_account(*, email: str, password: str) -> tuple[dict[str, Any], str, str]:
    normalized_email = email.strip().lower()
    with session_scope() as db:
        user = db.scalar(select(UserAccount).where(UserAccount.email == normalized_email))
        if user is None or not verify_password(user.password_hash, password):
            raise ValueError("Email or password is incorrect.")
        if not user.is_active:
            raise ValueError("This account is disabled.")
        app_env = os.getenv("APP_ENV", "development").strip().lower()
        if app_env in {"production", "prod"} and user.email_verified_at is None:
            raise ValueError("Email verification is required. Configure the production email verification provider before enabling sign-in.")
        raw_token = secrets.token_urlsafe(48)
        csrf_token = secrets.token_urlsafe(32)
        session = AuthSession(user_id=user.id, token_hash=_token_hash(raw_token), expires_at=datetime.now(timezone.utc) + timedelta(days=AUTH_SESSION_DAYS))
        db.add(session)
        db.flush()
        return _user_dict(user), raw_token, csrf_token



def issue_account_action_token(*, user_id: str, purpose: str, ttl_minutes: int) -> str:
    if purpose not in {"VERIFY_EMAIL", "RESET_PASSWORD"}:
        raise ValueError("Unsupported account-token purpose.")
    if ttl_minutes < 1 or ttl_minutes > 1440:
        raise ValueError("Account-token lifetime must be between 1 minute and 24 hours.")
    raw_token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    with session_scope() as db:
        user = db.get(UserAccount, user_id)
        if user is None or not user.is_active:
            raise ValueError("Account is not available.")
        old_tokens = db.scalars(select(AccountActionToken).where(
            AccountActionToken.user_id == user_id,
            AccountActionToken.purpose == purpose,
            AccountActionToken.consumed_at.is_(None),
        )).all()
        for old in old_tokens:
            old.consumed_at = now
        db.add(AccountActionToken(
            user_id=user_id, purpose=purpose, token_hash=_token_hash(raw_token),
            expires_at=now + timedelta(minutes=ttl_minutes),
        ))
    return raw_token


def issue_account_action_token_for_email(*, email: str, purpose: str, ttl_minutes: int) -> tuple[str, str, str] | None:
    normalized_email = email.strip().lower()
    with session_scope() as db:
        user = db.scalar(select(UserAccount).where(UserAccount.email == normalized_email, UserAccount.is_active.is_(True)))
        if user is None or (purpose == "VERIFY_EMAIL" and user.email_verified_at is not None):
            return None
        user_id, user_email, display_name = user.id, user.email, user.display_name
    token = issue_account_action_token(user_id=user_id, purpose=purpose, ttl_minutes=ttl_minutes)
    return token, user_email, display_name


def verify_account_email_token(raw_token: str) -> bool:
    if not raw_token or len(raw_token) > 200:
        return False
    now = datetime.now(timezone.utc)
    with session_scope() as db:
        token = db.scalar(select(AccountActionToken).where(
            AccountActionToken.token_hash == _token_hash(raw_token),
            AccountActionToken.purpose == "VERIFY_EMAIL",
            AccountActionToken.consumed_at.is_(None),
        ))
        if token is None:
            return False
        expires = token.expires_at if token.expires_at.tzinfo else token.expires_at.replace(tzinfo=timezone.utc)
        if expires <= now:
            token.consumed_at = now
            return False
        user = db.get(UserAccount, token.user_id)
        if user is None or not user.is_active:
            token.consumed_at = now
            return False
        token.consumed_at = now
        if user.email_verified_at is None:
            user.email_verified_at = now
    return True


def reset_password_with_token(*, raw_token: str, new_password: str) -> bool:
    password_hash = hash_password(new_password)
    if not raw_token or len(raw_token) > 200:
        return False
    now = datetime.now(timezone.utc)
    with session_scope() as db:
        token = db.scalar(select(AccountActionToken).where(
            AccountActionToken.token_hash == _token_hash(raw_token),
            AccountActionToken.purpose == "RESET_PASSWORD",
            AccountActionToken.consumed_at.is_(None),
        ))
        if token is None:
            return False
        expires = token.expires_at if token.expires_at.tzinfo else token.expires_at.replace(tzinfo=timezone.utc)
        if expires <= now:
            token.consumed_at = now
            return False
        user = db.get(UserAccount, token.user_id)
        if user is None or not user.is_active:
            token.consumed_at = now
            return False
        token.consumed_at = now
        user.password_hash = password_hash
        # A password change invalidates every active session for this account.
        sessions = db.scalars(select(AuthSession).where(
            AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None),
        )).all()
        for session in sessions:
            session.revoked_at = now
    return True

def get_auth_context(raw_token: str | None) -> dict[str, Any] | None:
    if not raw_token:
        return None
    now = datetime.now(timezone.utc)
    with session_scope() as db:
        session = db.scalar(select(AuthSession).where(AuthSession.token_hash == _token_hash(raw_token), AuthSession.revoked_at.is_(None)))
        if session is None:
            return None
        expires = session.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= now:
            return None
        user = db.get(UserAccount, session.user_id)
        if user is None or not user.is_active:
            return None
        active_student = db.get(StudentProfile, session.active_student_profile_id) if session.active_student_profile_id else None
        if active_student and active_student.parent_user_id != user.id:
            active_student = None
        return {"user": _user_dict(user), "session_id": session.id, "active_student": _student_dict(active_student) if active_student else None,
                "active_student_id": active_student.id if active_student else None}


def revoke_session(raw_token: str | None) -> None:
    if not raw_token:
        return
    with session_scope() as db:
        session = db.scalar(select(AuthSession).where(AuthSession.token_hash == _token_hash(raw_token), AuthSession.revoked_at.is_(None)))
        if session:
            session.revoked_at = datetime.now(timezone.utc)


def _student_dict(student: StudentProfile) -> dict[str, Any]:
    return {"id": student.id, "display_name": student.display_name, "education_system": student.education_system,
            "profile": student.profile_data, "consent_status": student.consent_status, "created_at": student.created_at.isoformat()}


def create_child_profile(*, parent_user_id: str, display_name: str, education_system: str, profile_data: dict[str, Any], development_attestation: bool) -> dict[str, Any]:
    app_env = os.getenv("APP_ENV", "development").strip().lower()
    # No external identity/age-verification provider is integrated in this MVP.
    if app_env in {"production", "prod"}:
        raise RuntimeError("Child profile creation is disabled in production until a verifiable parental-consent provider is integrated.")
    if not development_attestation:
        raise ValueError("Parent/guardian development consent acknowledgement is required.")
    status = "DEV_ATTESTED_NOT_VERIFIED"
    now = datetime.now(timezone.utc)
    with session_scope() as db:
        parent = db.get(UserAccount, parent_user_id)
        if parent is None or parent.role != "PARENT":
            raise PermissionError("Only a parent/guardian account can create a child profile.")
        student = StudentProfile(parent_user_id=parent_user_id, display_name=display_name.strip(), education_system=education_system,
                                 profile_data=profile_data, consent_status=status, consent_method="DEVELOPMENT_ATTESTATION", consent_granted_at=now)
        db.add(student)
        db.flush()
        db.add(ConsentAudit(student_profile_id=student.id, actor_user_id=parent_user_id, action="DEVELOPMENT_ATTESTATION_RECORDED",
                            details={"status": status, "note": "Not verifiable parental consent. Development/testing only."}))
        return _student_dict(student)


def list_children(parent_user_id: str) -> list[dict[str, Any]]:
    with session_scope() as db:
        rows = db.scalars(select(StudentProfile).where(StudentProfile.parent_user_id == parent_user_id, StudentProfile.is_active.is_(True)).order_by(StudentProfile.created_at)).all()
        return [_student_dict(row) for row in rows]


def select_child(*, parent_user_id: str, raw_token: str, student_profile_id: str) -> dict[str, Any]:
    with session_scope() as db:
        student = db.scalar(select(StudentProfile).where(StudentProfile.id == student_profile_id, StudentProfile.parent_user_id == parent_user_id, StudentProfile.is_active.is_(True)))
        if student is None:
            raise PermissionError("That learner profile does not belong to this parent account.")
        session = db.scalar(select(AuthSession).where(AuthSession.token_hash == _token_hash(raw_token), AuthSession.revoked_at.is_(None)))
        if session is None:
            raise PermissionError("Sign in again to select a learner profile.")
        session.active_student_profile_id = student.id
        return _student_dict(student)


def delete_child(*, parent_user_id: str, student_profile_id: str) -> None:
    with session_scope() as db:
        student = db.scalar(select(StudentProfile).where(StudentProfile.id == student_profile_id, StudentProfile.parent_user_id == parent_user_id))
        if student is None:
            raise LookupError("Learner profile not found.")
        db.query(QuizAttempt).filter(QuizAttempt.student_profile_id == student_profile_id).delete(synchronize_session=False)
        db.query(EducatorStudentAccess).filter(EducatorStudentAccess.student_profile_id == student_profile_id).delete(synchronize_session=False)
        db.query(ConsentAudit).filter(ConsentAudit.student_profile_id == student_profile_id).delete(synchronize_session=False)
        db.query(AuthSession).filter(AuthSession.active_student_profile_id == student_profile_id).update({"active_student_profile_id": None})
        db.delete(student)


def create_classroom(*, educator_user_id: str, class_name: str, school_name: str) -> tuple[dict[str, Any], str]:
    code = secrets.token_urlsafe(9).replace("-", "").replace("_", "").upper()[:12]
    row = EducatorClassroom(educator_user_id=educator_user_id, class_name=class_name.strip(), school_name=school_name.strip(),
                           invite_code_hash=_token_hash(code), invite_code_hint=code[-4:])
    with session_scope() as db:
        educator = db.get(UserAccount, educator_user_id)
        if educator is None or educator.role != "EDUCATOR":
            raise PermissionError("Only educator accounts can create classrooms.")
        db.add(row)
        db.flush()
        return {"id": row.id, "class_name": row.class_name, "school_name": row.school_name, "invite_code_hint": row.invite_code_hint,
                "created_at": row.created_at.isoformat()}, code


def list_classrooms(educator_user_id: str) -> list[dict[str, Any]]:
    with session_scope() as db:
        rows = db.scalars(select(EducatorClassroom).where(EducatorClassroom.educator_user_id == educator_user_id, EducatorClassroom.is_active.is_(True)).order_by(EducatorClassroom.created_at)).all()
        return [{"id": row.id, "class_name": row.class_name, "school_name": row.school_name, "invite_code_hint": row.invite_code_hint,
                 "created_at": row.created_at.isoformat()} for row in rows]


def grant_educator_access(*, parent_user_id: str, student_profile_id: str, invite_code: str, consent_to_share: bool) -> dict[str, Any]:
    if not consent_to_share:
        raise ValueError("Explicit parent/guardian permission to share learning progress is required.")
    with session_scope() as db:
        student = db.scalar(select(StudentProfile).where(StudentProfile.id == student_profile_id, StudentProfile.parent_user_id == parent_user_id, StudentProfile.is_active.is_(True)))
        if student is None:
            raise LookupError("Learner profile not found.")
        classroom = db.scalar(select(EducatorClassroom).where(EducatorClassroom.invite_code_hash == _token_hash(invite_code.strip().upper()), EducatorClassroom.is_active.is_(True)))
        if classroom is None:
            raise LookupError("Classroom invitation code is invalid or expired.")
        existing = db.scalar(select(EducatorStudentAccess).where(EducatorStudentAccess.classroom_id == classroom.id,
                            EducatorStudentAccess.student_profile_id == student.id))
        if existing and existing.revoked_at is None:
            return {"id": existing.id, "class_name": classroom.class_name, "status": "ALREADY_LINKED"}
        if existing:
            existing.revoked_at = None
            existing.granted_at = datetime.now(timezone.utc)
            existing.granted_by_parent_user_id = parent_user_id
            access = existing
        else:
            access = EducatorStudentAccess(classroom_id=classroom.id, educator_user_id=classroom.educator_user_id,
                                           student_profile_id=student.id, granted_by_parent_user_id=parent_user_id)
            db.add(access)
        db.add(ConsentAudit(student_profile_id=student.id, actor_user_id=parent_user_id, action="EDUCATOR_ACCESS_GRANTED",
                            details={"classroom_id": classroom.id, "educator_user_id": classroom.educator_user_id,
                                     "scope": "PROFILE_AND_LEARNING_PROGRESS"}))
        db.flush()
        return {"id": access.id, "class_name": classroom.class_name, "status": "LINKED"}


def list_child_educator_access(*, parent_user_id: str, student_profile_id: str) -> list[dict[str, Any]]:
    with session_scope() as db:
        student = db.scalar(select(StudentProfile).where(StudentProfile.id == student_profile_id, StudentProfile.parent_user_id == parent_user_id))
        if student is None:
            raise LookupError("Learner profile not found.")
        rows = db.execute(
            select(EducatorStudentAccess, EducatorClassroom, UserAccount)
            .join(EducatorClassroom, EducatorClassroom.id == EducatorStudentAccess.classroom_id)
            .join(UserAccount, UserAccount.id == EducatorStudentAccess.educator_user_id)
            .where(EducatorStudentAccess.student_profile_id == student_profile_id,
                   EducatorStudentAccess.revoked_at.is_(None))
        ).all()
        return [{"id": access.id, "classroom_id": classroom.id, "class_name": classroom.class_name,
                 "school_name": classroom.school_name, "educator_name": educator.display_name,
                 "granted_at": access.granted_at.isoformat(), "consent_scope": access.consent_scope}
                for access, classroom, educator in rows]


def revoke_educator_access(*, parent_user_id: str, student_profile_id: str, access_id: str) -> None:
    with session_scope() as db:
        access = db.scalar(select(EducatorStudentAccess).join(StudentProfile, StudentProfile.id == EducatorStudentAccess.student_profile_id)
                           .where(EducatorStudentAccess.id == access_id, EducatorStudentAccess.student_profile_id == student_profile_id,
                                  StudentProfile.parent_user_id == parent_user_id, EducatorStudentAccess.revoked_at.is_(None)))
        if access is None:
            raise LookupError("Active educator access not found.")
        access.revoked_at = datetime.now(timezone.utc)
        db.add(ConsentAudit(student_profile_id=student_profile_id, actor_user_id=parent_user_id, action="EDUCATOR_ACCESS_REVOKED",
                            details={"access_id": access_id, "educator_user_id": access.educator_user_id}))


def educator_classroom_students(*, educator_user_id: str, classroom_id: str) -> list[dict[str, Any]]:
    with session_scope() as db:
        classroom = db.scalar(select(EducatorClassroom).where(EducatorClassroom.id == classroom_id, EducatorClassroom.educator_user_id == educator_user_id, EducatorClassroom.is_active.is_(True)))
        if classroom is None:
            raise LookupError("Classroom not found.")
        rows = db.execute(select(StudentProfile, EducatorStudentAccess).join(EducatorStudentAccess, EducatorStudentAccess.student_profile_id == StudentProfile.id)
                          .where(EducatorStudentAccess.classroom_id == classroom_id, EducatorStudentAccess.educator_user_id == educator_user_id,
                                 EducatorStudentAccess.revoked_at.is_(None), StudentProfile.is_active.is_(True))).all()
        return [{"id": student.id, "display_name": student.display_name, "education_system": student.education_system,
                 "profile": student.profile_data, "linked_at": access.granted_at.isoformat()} for student, access in rows]


def educator_can_access_student(*, educator_user_id: str, student_profile_id: str) -> bool:
    with session_scope() as db:
        row = db.scalar(select(EducatorStudentAccess.id).where(EducatorStudentAccess.educator_user_id == educator_user_id,
                          EducatorStudentAccess.student_profile_id == student_profile_id, EducatorStudentAccess.revoked_at.is_(None)))
        return row is not None


def persist_quiz_attempt(*, student_profile_id: str, attempt_record: dict[str, Any]) -> bool:
    """Persist the privacy-minimised analytics record, never the selected answers."""
    with session_scope() as db:
        student = db.scalar(select(StudentProfile).where(StudentProfile.id == student_profile_id, StudentProfile.is_active.is_(True)))
        if student is None:
            return False
        attempt_id = str(attempt_record.get("attempt_id", ""))
        if not attempt_id:
            return False
        existing = db.scalar(select(QuizAttempt).where(QuizAttempt.quiz_id == attempt_id))
        if existing:
            return True
        db.add(QuizAttempt(quiz_id=attempt_id, student_profile_id=student_profile_id,
                           score=int(attempt_record.get("score", 0)), total=int(attempt_record.get("total", 0)),
                           accuracy=(float(attempt_record.get("accuracy_percent", 0)) / 100),
                           topic=str(attempt_record.get("topic", ""))[:160],
                           education_system=str(attempt_record.get("education_system", "")), result_data=attempt_record))
        return True


def get_student_attempts(student_profile_id: str) -> list[dict[str, Any]]:
    with session_scope() as db:
        rows = db.scalars(select(QuizAttempt).where(QuizAttempt.student_profile_id == student_profile_id).order_by(QuizAttempt.created_at)).all()
        return [row.result_data for row in rows]


def educator_student_attempts(*, educator_user_id: str, student_profile_id: str) -> list[dict[str, Any]]:
    if not educator_can_access_student(educator_user_id=educator_user_id, student_profile_id=student_profile_id):
        raise PermissionError("This learner has not granted active educator access.")
    return get_student_attempts(student_profile_id)


def clear_database_for_tests() -> None:
    with session_scope() as db:
        for model in (ConsentAudit, QuizAttempt, EducatorStudentAccess, EducatorClassroom, AuthSession, StudentProfile, UserAccount):
            db.query(model).delete(synchronize_session=False)
