"""Request models for the EcoQuiz AI API."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StudentProfileRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    semester: int = Field(ge=1, le=8)
    pathway_code: str | None = None
    student_name: str = Field(default="", max_length=100)
    institution_name: str = Field(default="", max_length=180)


class CreateQuizRequest(BaseModel):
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
