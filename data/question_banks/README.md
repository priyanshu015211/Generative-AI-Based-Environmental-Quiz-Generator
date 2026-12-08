# Curriculum question banks

Curriculum-specific practice banks are stored as versioned JSON files in this directory.

Each question should carry a stable `question_id`, `course_code`, `semester`, `pathway_code`, `module_number`, and a `concept` string that exactly matches a topic in the corresponding verified syllabus JSON. It also includes its question type, difficulty, prompt, options, answer, explanation, content origin, and editorial status.

The current pilot file, `vtu_be_aiml_2025_sem4.json`, contains original EcoQuiz practice drafts for four verified Semester IV courses. These are not official VTU examination questions and are marked `DRAFT_REVIEW_REQUIRED`. The API validates each mapping against both the detailed syllabus and the course-level scheme catalogue before serving it.
