# EcoQuiz AI — React + FastAPI Learning Studio

EcoQuiz AI is being developed as a curriculum-aware environmental learning platform. The current application uses a **React + JavaScript frontend** and a **Python + FastAPI backend**. Curriculum and question content remain in local JSON files; SQL/MySQL is intentionally deferred.

## Current implementation

- React/Vite web interface with Overview, My Curriculum, Question Bank, and Quiz Studio areas.
- FastAPI endpoints for health checks, curriculum discovery, course lookup, student profile validation, quiz creation, and quiz submission.
- VTU B.E. Artificial Intelligence and Machine Learning — 2025 scheme catalogue for semesters III–VIII, with common and final-year Scheme A/B pathways represented separately.
- Student academic profile stored locally in the user's browser using `localStorage` (no account or database).
- Subject and module explorer with course search, category filters, detailed-syllabus availability labels, and verified module accordions.
- Dedicated curriculum-linked question bank with 60 original practice drafts mapped to exact Semester IV syllabus topics across four verified courses and 20 modules.
- Strict question mapping checks against both the verified detailed syllabus and the course-level scheme catalogue; unmapped or mismatched records are filtered.
- Course-wide and module-specific mixed-format quizzes, with course/module/concept metadata returned during answer review.
- Verified detailed syllabus summaries for four Semester IV courses: `1BAI402`, `1BAI403`, `1BAI404`, and `1BCS407`.
- Explicit handling for records withheld because their detailed syllabus semester labels conflict with the course-level scheme catalogue.
- Environmental quiz workflow using the original sample question bank: topic, difficulty, format, 3–5 questions, scoring, answer review, and explanations.
- Curriculum quiz workflow using the separate VTU AIML practice bank: all-course or module-level selection, mixed question types, difficulty preference, scoring, and concept-tagged answer review.
- Correct answers and explanations are withheld from the frontend until quiz submission.
- Existing curriculum, question-bank, and profile tests are retained, with API integration tests added.

## Important scope boundaries

- The original 105-question environmental practice bank remains separate and is **not mapped** to VTU AIML course codes, semesters, subjects, modules, or concepts. A separate 60-item curriculum practice bank is mapped to four verified Semester IV courses.
- Curriculum-mapped questions are original EcoQuiz practice drafts, not official VTU examination questions. Every item is marked `DRAFT_REVIEW_REQUIRED` and needs educator review before it is used as exam-ready assessment content.
- The VTU seed contains course-level scheme metadata for semesters III–VIII; first-year semesters I–II are not loaded.
- Detailed syllabus topics are currently imported only for four verified Semester IV courses. The detailed pages for `1BAI401` and `1BAIL405` conflict with the catalogue semester and are withheld; Semester III source PDF carries a draft watermark; Semesters V–VIII detailed pages have not yet been imported.
- Only the VTU B.E. AIML 2025 catalogue is currently loaded. Other universities, branches, school boards, and classes are not selectable yet.
- Quiz attempts are held in FastAPI process memory and are cleared when the backend restarts. Quiz history is not persisted.
- Live LLM question generation, an AI tutor, YouTube recommendations, accounts, and SQL/MySQL integration are not implemented yet.
- The SQL schema and migration files are retained as future design material but are not connected to the running application.

## Project layout

```text
EcoQuiz-AI/
├── backend/
│   └── app/
│       ├── main.py
│       └── schemas.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ApiUnavailable.jsx
│   │   │   └── Sidebar.jsx
│   │   ├── pages/
│   │   │   ├── Overview.jsx
│   │   │   ├── CurriculumView.jsx
│   │   │   ├── QuizStudio.jsx
│   │   │   └── QuestionBank.jsx
│   │   ├── App.jsx
│   │   ├── api.js
│   │   └── styles.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── data/
│   ├── questions.json
│   ├── question_banks/vtu_be_aiml_2025_sem4.json
│   ├── curricula/college/vtu/be_aiml_2025.json
│   └── syllabi/college/vtu/be_aiml_2025_semester_4.json
├── src/
│   ├── curriculum/
│   │   ├── catalog_validator.py
│   │   ├── syllabus_service.py
│   │   └── question_bank_service.py
│   ├── student_profile/
│   ├── question_bank.py
│   └── validator.py
├── tests/
├── docs/
└── legacy/streamlit/
```

## Run locally on Windows

### 1. Start the FastAPI backend

From the project root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

FastAPI docs: `http://127.0.0.1:8000/docs`.

### 2. Start the React frontend

Open a second PowerShell terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Vite forwards `/api` calls to FastAPI on port `8000`.

## Run tests and build

From the project root:

```powershell
pytest -q
```

From the `frontend` directory:

```powershell
npm run build
```

## Curriculum source and provenance

The VTU AIML catalogue lives at `data/curricula/college/vtu/be_aiml_2025.json`. It records the source URL, catalogue URL, retrieval date, verification status, and known scope limitations. See `docs/PHASE_1_2_VTU_AIML_CATALOG.md`, `docs/PHASE_3_REACT_FASTAPI_MIGRATION.md`, `docs/PHASE_4_SUBJECT_MODULE_EXPLORER.md`, and `docs/PHASE_5_CURRICULUM_LINKED_QUESTION_BANK.md` for implementation details.

## Next development stage

Expand detailed syllabus coverage to additional semesters only after verifying the official source documents. Then add educator review workflows and student concept-level performance summaries. Do not treat draft question mappings as formal assessment content until reviewed.
