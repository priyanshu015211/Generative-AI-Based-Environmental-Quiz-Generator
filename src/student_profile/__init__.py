"""Student academic profile helpers for EcoQuiz AI."""

from .profile_service import (
    build_student_profile,
    get_available_semesters,
    get_courses_for_profile,
    get_pathway_options_for_semester,
    load_curriculum_catalog,
)
from .school_profile_service import (
    build_school_student_profile,
    get_school_profile_options,
    load_school_board_catalog,
)

__all__ = [
    "build_student_profile",
    "get_available_semesters",
    "get_courses_for_profile",
    "get_pathway_options_for_semester",
    "load_curriculum_catalog",
    "build_school_student_profile",
    "get_school_profile_options",
    "load_school_board_catalog",
]
