# EcoQuiz AI — React + FastAPI Learning Studio

EcoQuiz AI is being developed as a curriculum-aware environmental learning platform. The current application uses a **React + JavaScript frontend** and a **Python + FastAPI backend**. Curriculum and question content remain in local JSON files; SQL/MySQL is intentionally deferred.

## Current implementation

- React/Vite web interface with Overview, My Curriculum, Question Bank, Quiz Studio, and Performance areas; the curriculum profile now offers separate School and College tracks.
- FastAPI endpoints for health checks, school/college education options, school profile validation, VTU curriculum discovery, course lookup, quiz creation/submission, and in-memory performance analytics.
- VTU B.E. Artificial Intelligence and Machine Learning — 2025 scheme catalogue for semesters III–VIII, with common and final-year Scheme A/B pathways represented separately.
- Student academic profile stored locally in the user's browser using `localStorage` (no account or database); profile options cover CBSE, CISCE (ICSE/ISC), Karnataka State Board, and the existing VTU B.E. AIML college pathway.
- School pathway setup supports board, class/PUC year, academic session, medium of instruction, and an optional broad senior-secondary stream label.
- A partial source-linked CBSE Class 6, 2026–27, English-medium reference catalogue is imported from NCERT Grade 6 textbook references and NCERT CIET activity records. It contains seven subject/textbook records and 34 chapter/unit records; incomplete chapter indexes and textbook-reference-only subjects are explicitly labelled.
- CBSE Class VI R3 language selection is modelled as school-selected for 2026–27; EcoQuiz AI does not assign a language to a student by default. CBSE Computational Thinking and AI is represented separately as a cross-curricular framework, not a standalone subject.
- School learners are prevented from seeing the VTU engineering question bank; the environmental practice bank is clearly labelled as general, not board/class-aligned.
- Subject and module explorer with course search, category filters, detailed-syllabus availability labels, and verified module accordions.
- Dedicated curriculum-linked question bank with 60 original practice drafts mapped to exact Semester IV syllabus topics across four verified courses and 20 modules.
- Strict question mapping checks against both the verified detailed syllabus and the course-level scheme catalogue; unmapped or mismatched records are filtered.
- Course-wide and module-specific mixed-format quizzes, with course/module/concept metadata returned during answer review.
- Verified detailed syllabus summaries for four Semester IV courses: `1BAI402`, `1BAI403`, `1BAI404`, and `1BCS407`.
- Explicit handling for records withheld because their detailed syllabus semester labels conflict with the course-level scheme catalogue.
- Environmental quiz workflow using the original sample question bank: topic, difficulty, format, 3–5 questions, scoring, answer review, and explanations.
- Curriculum quiz workflow using the separate VTU AIML practice bank: all-course or module-level selection, mixed question types, difficulty preference, scoring, and concept-tagged answer review.
- Correct answers and explanations are withheld from the frontend until quiz submission.
- In-memory analytics record completed quizzes against an anonymous browser-local identifier and calculate weighted overall, course, module, and concept accuracy.
- Concept classification waits for at least two question responses; single-response misses are marked as provisional signals rather than confirmed weaknesses.
- Performance reports include recent attempts and review recommendations for concepts that meet the minimum evidence threshold.
- Existing curriculum, question-bank, and profile tests are retained, with API integration tests added.

## Important scope boundaries

- The original 105-question environmental practice bank remains separate and is **not mapped** to VTU AIML or school board course codes, semesters/classes, subjects, modules, or concepts. A separate 60-item curriculum practice bank is mapped to four verified Semester IV courses.
- Curriculum-mapped questions are original EcoQuiz practice drafts, not official VTU examination questions. Every item is marked `DRAFT_REVIEW_REQUIRED` and needs educator review before it is used as exam-ready assessment content.
- The VTU seed contains course-level scheme metadata for semesters III–VIII; first-year semesters I–II are not loaded.
- Detailed syllabus topics are currently imported only for four verified Semester IV courses. The detailed pages for `1BAI401` and `1BAIL405` conflict with the catalogue semester and are withheld; Semester III source PDF carries a draft watermark; Semesters V–VIII detailed pages have not yet been imported.
- The VTU B.E. AIML 2025 catalogue remains the only imported college syllabus. School profile selection is available for CBSE Classes 1–12, CISCE Classes 1–12 (CISCE school curriculum, ICSE, and ISC stages), and Karnataka State Board Classes 1–10 plus PUC I–II. The first school content import is limited to a partial CBSE Class 6, 2026–27, English-medium reference catalogue; other school selections remain profile-only.
- Quiz attempts and analytics are held in FastAPI process memory and are cleared when the backend restarts. The browser-local learner identifier is not authentication; there are no accounts, and progress is not persisted across backend restarts.
- Live LLM question generation, an AI tutor, YouTube recommendations, accounts, and SQL/MySQL integration are not implemented yet.
- The CBSE Class 6 catalogue is a partial NCERT/CIET source-linked reference import, not a complete school-specific CBSE scheme of studies. The other CBSE grades, CISCE grades, and Karnataka State Board grades remain profile-only until their curricula are separately verified and imported. The school question bank is not yet imported. The SQL schema and migration files are retained as future design material but are not connected to the running application.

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
│   │   │   ├── AcademicProfile.jsx
│   │   │   ├── SchoolCurriculum.jsx
│   │   │   ├── CollegeCurriculum.jsx
│   │   │   └── QuestionBank.jsx
│   │   ├── App.jsx
│   │   ├── api.js
│   │   └── styles.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── data/
│   ├── curricula/schools/board_catalog.json
│   ├── curricula/schools/cbse/class_06_2026_27_english.json
│   ├── questions.json
│   ├── question_banks/vtu_be_aiml_2025_sem4.json
│   ├── curricula/college/vtu/be_aiml_2025.json
│   └── syllabi/college/vtu/be_aiml_2025_semester_4.json
├── src/
│   ├── analytics/
│   │   └── performance_service.py
│   ├── curriculum/
│   │   ├── catalog_validator.py
│   │   ├── school_curriculum_service.py
│   │   ├── syllabus_service.py
│   │   └── question_bank_service.py
│   ├── student_profile/
│   │   ├── profile_service.py
│   │   └── school_profile_service.py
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

The VTU AIML catalogue lives at `data/curricula/college/vtu/be_aiml_2025.json`. It records the source URL, catalogue URL, retrieval date, verification status, and known scope limitations. See `docs/PHASE_8_CBSE_CLASS_6_CURRICULUM.md`, `docs/PHASE_7_SCHOOL_AND_COLLEGE_PATHWAYS.md`, `docs/PHASE_1_2_VTU_AIML_CATALOG.md`, `docs/PHASE_3_REACT_FASTAPI_MIGRATION.md`, `docs/PHASE_4_SUBJECT_MODULE_EXPLORER.md`, `docs/PHASE_5_CURRICULUM_LINKED_QUESTION_BANK.md`, and `docs/PHASE_6_PERFORMANCE_ANALYTICS.md` for implementation details.

## Application navigation

The frontend separates the academic workspace into dedicated navigation views: Academic Profile, School Curriculum, and College Curriculum. Question Bank, Quiz Studio, and Performance are independent pages. The shared top bar provides Back and Home actions on every page.

School and college profiles are saved in browser local storage for this no-database stage. After saving, the app opens the matching curriculum tab instead of redirecting to Overview.

## Next development stage

Extend the school catalogue to the next verified class/board selection, then build and educator-review a CBSE Class 6 question bank mapped to the imported subject/chapter records. Keep school and college question banks separated; do not generate board-aligned assessments until their source mappings are reviewed.
