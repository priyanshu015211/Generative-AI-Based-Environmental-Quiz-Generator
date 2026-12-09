"""Request models for the EcoQuiz AI API."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StudentProfileRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    semester: int = Field(ge=1, le=8)
    scheme_code: Literal["2022", "2025"] = "2025"
    pathway_code: str | None = None
    student_name: str = Field(default="", max_length=100)
    institution_name: str = Field(default="", max_length=180)


class SchoolProfileRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    board_code: Literal["CBSE", "CISCE", "KARNATAKA_STATE"]
    grade_code: str = Field(min_length=1, max_length=20)
    academic_session: str = Field(default="2026-27", min_length=7, max_length=7)
    medium_of_instruction: str = Field(default="English", min_length=1, max_length=60)
    study_stream: Literal["SCIENCE", "COMMERCE", "HUMANITIES", "VOCATIONAL", "NOT_SPECIFIED"] | None = None
    student_name: str = Field(default="", max_length=100)
    institution_name: str = Field(default="", max_length=180)


class CreateQuizRequest(BaseModel):
    learner_id: str = Field(default="anonymous", min_length=3, max_length=80, pattern=r"^[A-Za-z0-9._:-]+$", description="Deprecated compatibility field; ignored. Learner identity is derived from the signed HttpOnly session cookie.")
    topic: str = Field(min_length=1, max_length=100)
    difficulty: Literal["Easy", "Medium", "Hard"]
    question_type: Literal["MCQ", "True/False", "Scenario-based"]
    count: int

    @field_validator("count")
    @classmethod
    def validate_count(cls, value: int) -> int:
        if value not in {3, 4, 5}:
            raise ValueError("Question count must be 3, 4, or 5.")
        return value


class QuizSubmission(BaseModel):
    answers: dict[str, str | None] = Field(default_factory=dict)


class CreateCurriculumQuizRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    learner_id: str = Field(default="anonymous", min_length=3, max_length=80, pattern=r"^[A-Za-z0-9._:-]+$", description="Deprecated compatibility field; ignored. Learner identity is derived from the signed HttpOnly session cookie.")

    course_code: str = Field(min_length=3, max_length=30)
    module_number: int | None = Field(default=None, ge=1, le=20)
    difficulty: Literal["Easy", "Medium", "Hard"] = "Easy"
    count: int = Field(default=3, ge=3, le=5)

    @field_validator("count")
    @classmethod
    def validate_count(cls, value: int) -> int:
        if value not in {3, 4, 5}:
            raise ValueError("Question count must be 3, 4, or 5.")
        return value


class CreateEVSQuizRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    learner_id: str = Field(default="anonymous", min_length=3, max_length=80, pattern=r"^[A-Za-z0-9._:-]+$", description="Deprecated compatibility field; ignored. Learner identity is derived from the signed HttpOnly session cookie.")
    education_system: Literal["SCHOOL", "UNIVERSITY"]
    topic_id: str = Field(min_length=2, max_length=80)
    difficulty: Literal["Easy", "Medium", "Hard"] = "Easy"
    question_type: Literal["Mixed", "MCQ", "True/False", "Scenario-based"] = "Mixed"
    count: int = Field(default=3, ge=3, le=5)
    board_code: str | None = Field(default=None, max_length=30)
    grade_code: str | None = Field(default=None, max_length=20)
    academic_session: str | None = Field(default=None, max_length=7)
    medium_of_instruction: str | None = Field(default=None, max_length=60)
    semester: int | None = Field(default=None, ge=1, le=8)
    scheme_code: Literal["2022", "2025"] = "2025"
    pathway_code: str | None = Field(default=None, max_length=10)

    @field_validator("count")
    @classmethod
    def validate_evs_count(cls, value: int) -> int:
        if value not in {3, 4, 5}:
            raise ValueError("Question count must be 3, 4, or 5.")
        return value


class EVSProfileContextRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    learner_id: str = Field(default="anonymous", min_length=3, max_length=80, pattern=r"^[A-Za-z0-9._:-]+$", description="Deprecated compatibility field; ignored. Learner identity is derived from the signed HttpOnly session cookie.")
    education_system: Literal["SCHOOL", "UNIVERSITY"]
    topic_id: str = Field(min_length=2, max_length=100)
    board_code: str | None = Field(default=None, max_length=30)
    grade_code: str | None = Field(default=None, max_length=20)
    academic_session: str | None = Field(default=None, max_length=7)
    medium_of_instruction: str | None = Field(default=None, max_length=60)
    semester: int | None = Field(default=None, ge=1, le=8)
    scheme_code: Literal["2022", "2025"] = "2025"
    pathway_code: str | None = Field(default=None, max_length=10)


class GenerateEVSQuestionsRequest(EVSProfileContextRequest):
    difficulty: Literal["Easy", "Medium", "Hard"] = "Easy"
    question_type: Literal["Mixed", "MCQ", "True/False", "Scenario-based"] = "Mixed"
    count: int = Field(default=3, ge=3, le=5)


class EVSTutorRequest(EVSProfileContextRequest):
    session_id: str | None = Field(default=None, max_length=80)
    message: str = Field(min_length=2, max_length=1200)


class ReviewGeneratedQuestionRequest(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]
    reviewer_note: str = Field(default="", max_length=500)


class AccountRegisterRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=12, max_length=128)
    display_name: str = Field(min_length=1, max_length=100)
    role: Literal["PARENT", "EDUCATOR"]


class AccountLoginRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class AccountEmailRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    email: str = Field(min_length=5, max_length=254)


class AccountTokenRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    token: str = Field(min_length=20, max_length=200)


class PasswordResetRequest(AccountTokenRequest):
    new_password: str = Field(min_length=12, max_length=128)


class CreateManagedStudentRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    display_name: str = Field(min_length=1, max_length=80)
    education_system: Literal["SCHOOL", "UNIVERSITY"]
    profile: dict[str, Any]
    development_attestation: bool = False


class CreateClassroomRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    class_name: str = Field(min_length=1, max_length=100)
    school_name: str = Field(default="", max_length=180)


class GrantEducatorAccessRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    invite_code: str = Field(min_length=8, max_length=20)
    consent_to_share: bool = False
