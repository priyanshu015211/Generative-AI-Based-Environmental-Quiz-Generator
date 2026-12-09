# Phase 9 — EVS-only product scope and active learning flow

## Decision

EcoQuiz AI is an Environmental Studies (EVS), Environmental Education, Environmental Science, and related environmental learning/assessment platform for school and college learners. Academic profiles remain as context for selecting the appropriate EVS content. The product is not a general multi-subject LMS.

## Active content

### School
- Profile choices: CBSE, CISCE (CISCE school pathway / ICSE / ISC), and Karnataka State Board.
- Active EVS catalogue and question bank: CBSE Class 6, 2026–27, English medium only.
- Catalogue: `data/curricula/evs/cbse/class_06_2026_27_english.json`.
- Bank: `data/question_banks/schools/cbse_class_06_evs_2026_27_english.json`.
- Six topic groups and 36 original EcoQuiz practice drafts. All questions remain `DRAFT_REVIEW_REQUIRED`.
- Other boards/classes are profile-only until their environmental content has been verified and imported.
- The CBSE Class 6 environmental topics are an interdisciplinary subset of the NCERT Grade 6 *Curiosity* chapters `Diversity in the Living World` and `Nature's Treasures`; the catalogue does not claim a standalone EVS subject or a complete syllabus import.

### College
- Current academic profile context: VTU B.E. AIML 2025 scheme, semesters III–VIII.
- Active bank: `data/questions.json`, 105 general college-level environmental practice questions.
- Topics: Climate Change, Biodiversity, Waste Management, Pollution, Renewable Energy, Water Conservation, and Sustainable Development.
- The bank manifest (`data/question_banks/college/general_evs_manifest.json`) explicitly marks the content as not mapped to a specific university/course/semester and review recommended.
- A title match for an environmental course is contextual only; no detailed VTU EVS syllabus mapping is claimed.

## Retired content

The previous 60-question technical-course bank, detailed technical syllabus, and all-subject CBSE catalogue were moved beneath `legacy/` so active code does not load or serve them. Retired API endpoints for general/technical quizzes now return HTTP `410 Gone`. The active `/api/quiz/evs` endpoint accepts only school-profile EVS quizzes or college general EVS quizzes.

## Active API flow

- `GET /api/education/options`: provides school and college profile options with current EVS coverage information.
- `GET /api/evs/options`: returns only profile-appropriate EVS topic and question availability.
- `POST /api/quiz/evs`: creates a quiz from the matching school EVS bank or general college EVS bank.
- `POST /api/quiz/{quiz_id}/submit`: submits the EVS quiz and returns answer explanations.
- `GET /api/analytics/summary`: reports EVS topic/concept performance.

The old technical course-list, syllabus, curriculum-quiz, and generic-quiz routes are retired with HTTP `410 Gone`.

## Storage

- Curriculum/question data: versioned JSON files.
- Profile: browser `localStorage`.
- Quiz sessions and attempts: FastAPI process memory.
- SQL/MySQL: deliberately deferred until later account/persistence work.

## Validation

The EVS API integration tests verify exact school profile matching, unsupported profile behavior, general college EVS scope, topic/question selection, answer hiding until submission, EVS analytics, and rejection of retired non-EVS endpoints.

## Verification performed for this phase

- Python suite: 109 tests passed.
- Python compile checks: backend entry point, request schemas, EVS service, and performance analytics compiled successfully.
- Frontend source parse: all 14 JavaScript/JSX files parsed; relative imports resolved.
- Data checks: all JSON files under `data/` parsed successfully.
- Vite production build: not run because `frontend/node_modules` is not installed in the working environment. Run `npm install` and `npm run build` locally to verify the full production bundle.

## Current bank counts

- School pilot: 36 questions across 6 EVS topic groups (6 per topic), marked draft and requiring educator review.
- College general practice: 105 questions across 7 environmental topic areas, marked review recommended and not university-syllabus mapped.
