# Phase 5 — Curriculum-Linked Question Bank

## Goal

Add a question bank that connects practice questions to the loaded VTU B.E. AIML 2025 curriculum without changing the existing environmental practice bank or introducing SQL/MySQL.

## Current pilot scope

The current question bank covers only the four courses whose detailed Semester IV syllabus records are marked verified in the project:

| Course code | Course | Modules | Practice questions |
|---|---|---:|---:|
| `1BAI402` | Design and Analysis of Algorithms | 5 | 15 |
| `1BAI403` | Database Management Systems | 5 | 15 |
| `1BAI404` | Machine Learning | 5 | 15 |
| `1BCS407` | Biology for Computer Engineers | 5 | 15 |
| **Total** | | **20** | **60** |

Each module currently has three questions: one MCQ, one True/False, and one scenario-based item. The bank uses Easy, Medium, and Hard difficulty labels. Course-wide quizzes can contain 3, 4, or 5 questions; a module-specific quiz is limited to 3 because that is the current module-level coverage.

## Mapping and validation

The source data is `data/question_banks/vtu_be_aiml_2025_sem4.json`.

Each record contains:

- A stable question identifier.
- Course code, semester, and pathway.
- Module number.
- A concept/topic string copied exactly from the corresponding syllabus module topic list.
- Question type, difficulty, prompt, options, answer, and explanation.
- `content_origin: ORIGINAL_ECOQUIZ_PRACTICE` and `editorial_status: DRAFT_REVIEW_REQUIRED`.

`src/curriculum/question_bank_service.py` verifies the mapping against both the detailed syllabus JSON and the VTU course catalogue. A question is excluded if its course is not in the verified syllabus, if its course metadata disagrees with the scheme catalogue, or if its module/concept does not match the syllabus record. Similar wording alone is not accepted as a curriculum mapping.

## Content status and limitations

These are original EcoQuiz practice drafts authored against the listed syllabus topics. They are **not official VTU question-paper questions**, and they have not yet received independent educator review. They must remain labelled as draft practice content until reviewed for correctness, level, ambiguity, and syllabus coverage.

The 105-question environmental practice bank in `data/questions.json` remains separate and unmapped to VTU courses. The new curriculum question bank does not relabel those environmental questions as AIML course content.

This pilot covers only Semester IV and the COMMON pathway. It does not imply that the other semesters, withheld courses, branches, universities, school boards, or curricula have mapped question coverage.

## API

- `GET /api/question-bank/options` — returns course, module, concept and available question-count coverage for validated curriculum questions.
- `POST /api/quiz/curriculum` — creates a curriculum-specific mixed-format quiz for a course or one module.
- `POST /api/quiz/{quiz_id}/submit` — submits answers and returns score, answer explanations, and the course/module/concept metadata for each question.

Correct answers and explanations are retained by the backend until submission. Quiz sessions remain in API process memory and are cleared when the backend restarts.

The existing endpoints remain available:

- `GET /api/quiz/options` and `POST /api/quiz` continue to use the original environmental question bank.
- Curriculum-linked question-bank selection is separate and uses the new `/api/quiz/curriculum` endpoint.

## Frontend

A dedicated Question Bank page allows students to:

- Browse the four currently available courses.
- Inspect the five module groups and exact syllabus topic labels for each course.
- Choose an all-course or module-specific practice set.
- Set a preferred difficulty and question count.
- Answer mixed-format questions and review explanations with their mapped module/concept labels.

The page requires the saved academic profile to match Semester IV / COMMON before it enables quiz creation. Other profiles can browse the content but are prompted to update their academic profile before starting a quiz.

## No database change

All curriculum and question-bank data remains in JSON. Student profiles remain in browser storage, and quiz sessions remain in process memory. SQL/MySQL schema files are retained as future design material and are not executed or connected in this phase.

## Validation

From the project root:

```powershell
pytest -q
```

From `frontend`:

```powershell
npm install
npm run dev
npm run build
```
