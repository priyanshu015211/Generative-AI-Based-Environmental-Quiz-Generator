# EcoQuiz AI

**An EVS-only learning and assessment platform for school and college learners.**

EcoQuiz AI uses a student's school board/class or college programme/semester as learning context, but the active learning domain is strictly Environmental Studies (EVS), Environmental Education, Environmental Science, and related environmental topics.

The platform is being built with a React + JavaScript frontend and a Python + FastAPI backend. Curriculum and question-bank content is stored in versioned JSON files; quiz attempts and analytics are held in API process memory for this stage. SQL/MySQL is intentionally deferred.

## Product scope

### School learners

Academic profile pathways currently available:

- CBSE: Classes 1–12.
- CISCE: Classes 1–8 under the CISCE school pathway, Classes 9–10 under ICSE, and Classes 11–12 under ISC.
- Karnataka State Board: Classes 1–10 and PUC I / PUC II.

These are profile options, not proof that EVS content is available for every class. The only active school EVS pilot currently imported is:

- CBSE, Class 6, academic session 2026–27, English medium.
- Six environment-focused topic groups from NCERT Grade 6 *Curiosity* references: biodiversity and habitats; endangered species and conservation; natural resources; water conservation; forests and soil; waste reduction and recycling.
- 36 original EcoQuiz practice questions, marked `DRAFT_REVIEW_REQUIRED` and requiring educator review.

The catalogue explicitly represents environmental education as an interdisciplinary subset. It does not claim that CBSE prescribes a standalone EVS subject in Class 6 or that the full Class 6 syllabus has been imported. Other school board/class combinations remain profile-only until their environmental content is independently verified and imported.

### College learners

- The current profile context uses the VTU B.E. AIML programme and semester/pathway selection.
- The active college bank contains 105 general environmental practice questions across Climate Change, Biodiversity, Waste Management, Pollution, Renewable Energy, Water Conservation, and Sustainable Development.
- This bank is **not mapped to a specific VTU course, university syllabus, semester, or examination**.
- The VTU academic catalogue is retained only to provide profile context and identify clearly environmental course-title records. A course-title match is not a verified detailed syllabus or a claim that the general question bank is syllabus-aligned.

The active application does not expose or serve question banks for DAA, DBMS, Machine Learning, Mathematics, English, or other non-EVS subjects. Historical non-EVS catalogue and question-bank files are retained under `legacy/` for reference and are not loaded by active EVS APIs.

## Main features

- Separate school and college academic profiles.
- EVS-only topic catalogue and profile-specific question-bank availability.
- School questions are served only for the exact imported board, class, academic session, and medium.
- College learners can practise the general environmental bank, with a clear notice that it is not university-syllabus mapped.
- Topic-specific quiz creation, difficulty selection, question formats, scoring, and answer explanations.
- Correct answers and explanations are withheld until quiz submission.
- EVS topic/concept performance reports and recent attempt history.
- Independent navigation pages for Academic Profile, School EVS, College EVS, EVS Question Bank, EVS Quiz Studio, and Performance, with shared Back and Home controls.

## Current active data files

```text
EcoQuiz-AI/
├── backend/
│   └── app/
│       ├── main.py
│       └── schemas.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   └── styles.css
│   ├── package.json
│   └── vite.config.js
├── data/
│   ├── curricula/
│   │   ├── evs/cbse/class_06_2026_27_english.json
│   │   ├── schools/board_catalog.json
│   │   └── college/vtu/be_aiml_2025.json
│   ├── question_banks/
│   │   ├── schools/cbse_class_06_evs_2026_27_english.json
│   │   └── college/general_evs_manifest.json
│   └── questions.json
├── src/
│   ├── analytics/performance_service.py
│   ├── curriculum/evs_service.py
│   ├── student_profile/
│   └── validator.py
├── tests/
├── docs/
└── legacy/
    ├── retired_curricula/
    ├── retired_question_banks/
    ├── retired_syllabi/
    └── streamlit/
```

## API overview

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | Backend health check |
| `GET /api/education/options` | School-board and college-profile choices plus loaded EVS coverage |
| `GET /api/curriculum` | College profile context only (programme, semesters and pathways) |
| `GET /api/evs/options` | EVS-only topics, question counts, source notes and profile-specific availability |
| `POST /api/profile/school` | Validate and return a school profile and its EVS coverage status |
| `POST /api/profile` | Validate and return the current VTU college profile |
| `POST /api/quiz/evs` | Create a school- or college-profile EVS quiz |
| `POST /api/quiz/{quiz_id}/submit` | Submit a quiz and reveal review feedback |
| `GET /api/analytics/summary` | Return learner-scoped EVS performance summary |

Legacy non-EVS question-bank and quiz endpoints return `410 Gone` and are not part of the active application flow.

## Run locally on Windows

### 1. Backend

From the project root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

FastAPI documentation is available at `http://127.0.0.1:8000/docs`.

### 2. Frontend

Open a second PowerShell terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite forwards `/api` requests to the FastAPI backend on port `8000`.

### 3. Tests and production build

From the project root:

```powershell
pytest -q
```

From the `frontend` directory:

```powershell
npm run build
```

## Storage and limitations

- School and college profiles are stored in browser `localStorage` for this database-free stage.
- Quiz attempts and analytics are held in FastAPI process memory and are cleared when the backend restarts.
- The browser-local learner identifier is not authentication. There are no user accounts or multi-device synchronisation yet.
- School EVS questions are original practice drafts and require educator review; they are not official board examination questions.
- College EVS questions are general practice and are not mapped to a specific university or semester syllabus.
- Live LLM question generation, AI tutor/chatbot, YouTube recommendations, accounts, and SQL/MySQL persistence are not implemented yet.
- No full syllabus has been imported for CBSE, CISCE, or Karnataka State Board. Only the exact CBSE Class 6 EVS pilot is active for school quizzes.

## Curriculum provenance

The active CBSE Class 6 EVS subset records source identifiers and source URLs in `data/curricula/evs/cbse/class_06_2026_27_english.json`. It references Ministry of Education context on interdisciplinary environmental education, the NCERT CIET Grade 6 activity register, and the NCERT *Curiosity* Grade 6 environmental chapters. These references support the topic subset; the EcoQuiz questions themselves are original draft practice items.

See `docs/PHASE_9_EVS_ONLY_SCOPE.md` for the scope change and active/retired content separation, and `docs/PHASE_8_CBSE_CLASS_6_CURRICULUM.md` for the initial source import history.
