# EcoQuiz AI — Initial Data Model

This is a logical model for review, not a deployed database schema.

## Academic hierarchy

- `boards`: CBSE, CISCE/ICSE, state-board identities, other boards
- `curriculum_versions`: board, state (if applicable), academic year/version, source
- `programs`: school or college pathway; qualification and degree/course metadata
- `grades_semesters`: class/standard or college semester/year
- `subjects`: subject offered by a curriculum/program
- `chapters_units`: chapter (school) or unit/module (college)
- `concepts`: assessable learning concepts within a chapter/unit

## Assessment and learning

- `questions`: question text, type, difficulty, explanation, status, provenance
- `question_options`: answer choices for objective questions
- `question_concept_mappings`: question-to-concept relationship
- `question_curriculum_mappings`: question-to-curriculum relationship
- `quizzes`: quiz configuration
- `quiz_attempts`: one student's attempt
- `student_answers`: answer given for each question in an attempt
- `concept_performance`: aggregated student performance by concept
- `videos`: YouTube video metadata and topic/concept mapping
- `chat_sessions`: chatbot conversation session
- `chat_messages`: messages within a session

## Important relationships

- One board can have many curriculum versions.
- A state board must identify its state; "State Board" alone is not a unique curriculum.
- A curriculum version contains subjects, chapters/units and concepts.
- A question can map to one or more concepts and reviewed curriculum versions.
- A quiz attempt belongs to one student and records individual answers.
- Concept performance is derived from scored answers; it should not be stored as an untraceable manually entered score.
- Videos should map to concepts/topics and include the source URL and retrieval/verification metadata.

## Decisions still required before database implementation

1. Which state boards should be supported in the first release?
2. Which college courses/branches should be supported first?
3. Which academic year/curriculum versions are in scope?
4. Which languages should be supported?
5. Should student accounts be required for the first usable release, or should guest quizzes remain available?

Do not seed made-up syllabus mappings. Curriculum content must be sourced and versioned.
