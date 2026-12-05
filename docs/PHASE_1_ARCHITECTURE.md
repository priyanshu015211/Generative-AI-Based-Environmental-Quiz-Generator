# EcoQuiz AI — Phase 1 Architecture

## Current baseline

The repository is an early Streamlit prototype. It currently has:
- One Streamlit entry point (`app.py`).
- A JSON question bank (`data/questions.json`).
- Static question selection (`src/question_bank.py`).
- Structural question validation (`src/validator.py`).
- Tests for question selection and validation.

The current application is not yet an LLM-powered system. It uses prepared sample questions.

## Phase 1 decisions

1. Keep the existing Streamlit application working during the foundation phase.
2. Introduce modular packages gradually; do not rewrite the app in one step.
3. Keep curriculum metadata separate from question content.
4. Support school pathways (CBSE, ICSE, state boards) and college pathways.
5. Treat state board as a family of boards, with an explicit state/board identifier.
6. Keep the question bank independent from the UI.
7. Do not add API keys or credentials to source control.
8. Add MySQL persistence only after the academic data model is reviewed.

## Proposed module responsibilities

| Package | Responsibility |
|---|---|
| authentication | User identity and session handling |
| curriculum | Boards, grades, courses, semesters, subjects, chapters and concepts |
| question_bank | Question loading, filtering, metadata and validation |
| quiz_engine | Quiz assembly, attempts, scoring and review |
| ai_generation | Controlled generation of questions from approved curriculum context |
| chatbot | Student-facing concept tutor |
| video_recommendation | YouTube search and curated video matching |
| analytics | Topic-level mastery, strengths and learning gaps |
| database | Persistence and repository access |

## Academic pathways

### School
- Board type: CBSE, ICSE, State Board, Other
- For state boards: state and board identifier are required.
- Class/standard: 1–12 (actual availability depends on configured curriculum)
- Subject → chapter → concept

### College
- Institution/curriculum (optional initially)
- Qualification: UG or PG
- Degree/course
- Branch/specialization (where applicable)
- Semester/year
- Subject → unit/module → concept

The app must not assume that every subject or curriculum exists for every board or class. Available choices should come from configured curriculum records.

## Question metadata (target)

Every question should eventually include:
- stable question ID
- question text and type
- options and correct answer
- explanation
- difficulty
- concept ID (required for concept analytics)
- curriculum mapping(s)
- source/provenance and verification status
- language
- active/review status

A question may map to more than one curriculum only after that mapping has been reviewed.

## Implementation boundaries

Phase 1 creates the structure and records the architecture. It does not yet implement:
- user authentication
- database connectivity
- board-specific syllabus content
- LLM question generation
- chatbot
- YouTube API integration
- concept mastery analytics

These will be developed and tested as separate phases.


## Phase 1.1
See `PHASE_1_1_ACADEMIC_DATA_MODEL.md` and `../src/database/schema_phase_1_1.sql` for the detailed academic hierarchy and initial MySQL DDL.
