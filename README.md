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

Profile availability is broader than curriculum/question-bank coverage. The following exact EVS-only scopes are currently loaded for 2026–27, English medium:

| Board | Class | Topics | Practice questions | Source scope |
|---|---:|---:|---:|---|
| CBSE | 6 | 6 | 36 | NCERT Grade 6 environmental topic subset |
| CBSE | 9 | 5 | 15 | Environmental subset within integrated Science |
| CBSE | 10 | 4 | 12 | Natural Resources/environment subset within Science |
| CISCE | 9 | 8 | 24 | April 2026 Environmental Science resource material |
| CISCE | 10 | 7 | 21 | April 2026 Environmental Science resource material |

All 108 school questions are original EcoQuiz practice drafts marked `DRAFT_REVIEW_REQUIRED`. They are not official board exam questions. The CBSE Class IX and X records are environmental subsets within integrated Science, not separate standalone EVS subjects. The CISCE IX–X records follow resource material; school adoption and later board updates must be checked by the institution.

Other CBSE/CISCE classes and all Karnataka State Board classes/PUC remain profile-only until class-specific EVS material is verified and imported. The exact loaded and pending combinations are listed in `data/curricula/evs/school_evs_registry.json`.

### College learners

- The VTU B.E. AIML 2025 profile remains available with semester/pathway context. Its 105-question bank is general college EVS practice and is **not mapped** to a specific VTU course or semester syllabus.
- A separate verified EVS mapping is available for VTU B.E. AIML **2022 Scheme, Semester V**, course **BCS508 — Environmental Studies and E-Waste Management**.
- The BCS508 mapping contains 77 draft practice questions across five official modules: Ecosystem and Sustainability (18), Natural Resources and Energy (25), Environmental Pollution (15), Waste Management (14), and E-Waste Management (5).
- The 77 mapped records combine 65 questions selected from the general college bank and 12 additional original module-specific practice questions. They are not official VTU exam questions and require educator review.
- The BCS508 2022 mapping must not be applied to the VTU AIML 2025 scheme. The 2022 profile catalogue is intentionally minimal and only represents its verified Semester V EVS course context.

The active application does not expose or serve question banks for DAA, DBMS, Machine Learning, Mathematics, English, or other non-EVS subjects. Historical non-EVS catalogue and question-bank files are retained under `legacy/` for reference and are not loaded by active EVS APIs.

## Main features

- Separate school and college academic profiles.
- EVS-only topic catalogue and profile-specific question-bank availability.
- School questions are served only for the exact imported board, class, academic session, and medium.
- College learners can practise the general EVS bank under the 2025 profile or the explicitly mapped BCS508 module bank under the VTU AIML 2022 Scheme Semester V profile.
- Age-stage-aware difficulty policies, automated question-bank structural QA, topic-specific quiz creation, question formats, scoring and answer explanations.
- Correct answers and explanations are withheld until quiz submission.
- EVS topic/concept performance reports and recent attempt history.
- Independent navigation pages for Academic Profile, School EVS, College EVS, EVS Question Bank, EVS Quiz Studio, and Performance, with shared Back and Home controls.

## Current active data files

```text
EcoQuiz-AI/
├── backend/app/                 # FastAPI routes and request schemas
├── frontend/src/                # React pages, shared components and API client
├── data/
│   ├── curricula/
│   │   ├── schools/board_catalog.json # Profile choices, not syllabus imports
│   │   ├── evs/
│   │   │   ├── cbse/             # Class 6, 9 and 10 EVS-only scopes
│   │   │   ├── cisce/            # Class 9 and 10 resource-material scopes
│   │   │   └── school_evs_registry.json
│   │   └── college/vtu/
│   │       ├── be_aiml_2022_bcs508_evs.json
│   │       ├── be_aiml_2022_evs_profile.json
│   │       └── be_aiml_2025.json
│   ├── question_banks/
│   │   ├── schools/              # 108 school EVS practice drafts
│   │   └── college/              # General and BCS508-mapped EVS banks
│   └── questions.json            # General college EVS practice source
├── src/
│   ├── analytics/                # EVS learner performance aggregation
│   ├── curriculum/               # EVS catalogue, quality and mapping services
│   └── student_profile/          # School and college profile validation
├── tests/
├── docs/                         # Phase 9–12 implementation notes
└── legacy/                       # Retired non-EVS material, not served by active APIs
```

## API overview

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | Backend health check |
| `GET /api/education/options` | School-board and college-profile choices plus loaded EVS coverage |
| `GET /api/curriculum` | VTU AIML 2025 profile context (programme, semesters and pathways) |
| `GET /api/evs/options` | EVS-only topics, question counts, source notes and profile-specific availability |
| `POST /api/profile/school` | Validate and return a school profile and its EVS coverage status |
| `POST /api/profile` | Validate VTU AIML 2022/2025 profile context using `scheme_code` |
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
- All imported school EVS questions are original practice drafts and require educator review; they are not official board examination questions.
- The college 2025 bank is general practice and is not syllabus-mapped. The separate 2022 BCS508 bank is module-mapped to the official syllabus but its original practice questions still require educator review.
- Live LLM question generation, AI tutor/chatbot, YouTube recommendations, accounts, and SQL/MySQL persistence are not implemented yet.
- School quiz availability is currently limited to CBSE Classes 6, 9, 10 and CISCE Classes 9, 10 (English, 2026–27). Karnataka State Board remains profile-only because verified class-wise EVS content was not retrieved in this source review. Other grades are also not imported yet.

## Curriculum provenance

Every active school EVS catalogue records source identifiers and source URLs. CBSE/CISCE source-unit ordinals are catalogue identifiers only; they are not invented official chapter numbers. CBSE IX and X refer to the official 2026–27 CBSE Science curriculum environmental content; CISCE IX and X refer to the Council's April 2026 Environmental Science resource material; CBSE Class 6 retains its NCERT/CIET references. The VTU BCS508 catalogue links both the official AIML 2022 scheme and the detailed BCS508 syllabus. Source references support the scope and mapping, while EcoQuiz questions remain original practice drafts.

See `docs/PHASE_9_EVS_ONLY_SCOPE.md` for the EVS-only scope; `docs/PHASE_10_EVS_QUESTION_QUALITY_AND_AGE_ADAPTATION.md`, `docs/PHASE_11_SCHOOL_EVS_CURRICULUM_EXPANSION.md`, and `docs/PHASE_12_COLLEGE_EVS_SCHEME_MAPPING.md` for the latest expansion details.
