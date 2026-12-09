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
- EVS topic/concept performance reports, recent attempt history and a rule-based personalised learning plan.
- AI EVS question generation through the OpenAI Responses API using structured JSON output. Generated questions are saved separately as review-required drafts and never enter the active question bank automatically.
- Topic- and learner-stage-scoped EVS tutor conversations through the OpenAI Responses API.
- Gemini-assisted, age-aware YouTube search phrases with direct YouTube search links. No YouTube Data API key is required; external results still require adult/educator review before recommending them to children.
- Independent navigation pages for Academic Profile, School EVS, College EVS, EVS Question Bank, EVS Quiz Studio, AI Question Generator, EVS Tutor, Learning Videos, Personalised Learning Path and Performance, with shared Back and Home controls.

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
│   ├── ai_generation/            # OpenAI Responses API and JSON draft review store
│   ├── analytics/                # EVS analytics and rule-based learning plans
│   ├── chatbot/                  # Topic-scoped EVS tutor sessions
│   ├── curriculum/               # EVS catalogue, quality and mapping services
│   ├── student_profile/          # School and college profile validation
│   └── video_recommendation/     # Gemini search-phrase generation + YouTube links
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
| `GET /api/ai/status` | Report whether OpenAI, YouTube and educator review are configured (never returns keys) |
| `POST /api/ai/questions/generate` | Generate topic-scoped EVS question drafts (OpenAI key required) |
| `GET /api/ai/question-drafts?learner_id=...` | List local JSON drafts for the browser learner identifier |
| `GET /api/ai/question-drafts/review-queue` | Educator-only pending review queue (`X-Educator-Token`) |
| `POST /api/ai/question-drafts/{draft_id}/{question_id}/review` | Educator-only approve/reject decision; approved drafts still require controlled manual export |
| `POST /api/ai/tutor/chat` | Topic- and learner-stage-scoped EVS tutor conversation (OpenAI key required) |
| `POST /api/videos/recommendations` | Search YouTube for the selected EVS topic (YouTube key required; otherwise returns a search-page fallback) |
| `GET /api/learning/plan?learner_id=...` | Return topic/concept priorities, recent accuracy trend and advisory next difficulty |

Legacy non-EVS question-bank and quiz endpoints return `410 Gone` and are not part of the active application flow.

## Run locally on Windows

### 1. Backend

From the project root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and add API keys only on the backend machine when you need AI/video features.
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

## AI and learning-resource configuration

Copy `.env.example` to `.env` in the project root. Keep real credentials out of Git and out of frontend environment variables.

- `OPENAI_API_KEY`: enables AI EVS question generation and the EVS tutor. The backend calls the OpenAI Responses API. `OPENAI_MODEL` defaults to `gpt-4o-mini` and can be changed to another model available to your API account.
- `GEMINI_API_KEY`: optionally enables Gemini-generated, age-aware YouTube search phrases. `GEMINI_MODEL` defaults to `gemini-3.8-flash`. The app opens a normal YouTube search results page; no YouTube Data API key or Google Cloud YouTube project is required. Without a Gemini key, a deterministic age-aware search phrase is used.
- `EDUCATOR_REVIEW_TOKEN`: protects the educator-only draft review endpoints. Use a long random secret. Never put this value in the React app or expose it to students.
- `ECOQUIZ_DRAFTS_PATH`: optional path override for the local JSON question-draft store.

### AI question generation and review

Question generation is constrained to the selected EVS topic, learner stage, available concepts, curriculum scope notes and source metadata (source titles/URLs). The current integration does **not** retrieve or read complete textbooks/PDFs from those URLs; it is topic/context-scoped, not a full-text RAG pipeline. The application validates output structure, selected concepts, format, answer-option consistency and requested difficulty. Validation does not prove factual correctness.

All generated questions are stored in `data/ai_generated/question_drafts.json` and remain `AI_DRAFT_REVIEW_REQUIRED`. Students can download their draft JSON. An educator must set `EDUCATOR_REVIEW_TOKEN` and use the protected review queue and review endpoint (for example through FastAPI `/docs` with the `X-Educator-Token` header). An approved draft is marked `APPROVED_FOR_MANUAL_EXPORT`; it is **not** automatically placed into the active quiz bank. The review token is a local prototype control, not a substitute for educator accounts, roles, audit infrastructure or production identity management.

### EVS tutor

The tutor is scoped to one imported EVS topic and uses the learner-stage prompt guidance. It receives curriculum metadata and reference URLs, not the complete referenced textbook pages. Tutor messages and sessions remain in API memory; they disappear on backend restart. Do not enter names, addresses, phone numbers, school identifiers or other personal information in tutor messages. The API limits message length and caps session history, but these prototype controls are not a complete child-safety or abuse-prevention system.

### YouTube recommendations

The backend optionally asks Gemini to create one concise, age-aware search phrase from the selected EVS topic and the learner's academic context. EcoQuiz then opens an ordinary YouTube search URL. It does not call the YouTube Data API, retrieve video metadata, create thumbnails, rank individual videos or claim to verify video content. No `YOUTUBE_API_KEY` or Google Cloud YouTube project is required. If `GEMINI_API_KEY` is unavailable or Gemini cannot respond, the service uses a deterministic search phrase instead. Video-query generation is limited to eight requests per signed browser session, 20 per client IP and 80 per API process per UTC day. YouTube search results can include inaccurate, promotional or unsuitable material; parent/educator review is required before recommending videos to children.

### Personalised learning

The learning plan is deterministic and rule-based, not a trained AI prediction model. It uses completed EVS attempts to summarise topic and concept accuracy, highlight focus topics, show a recent trend and suggest one allowed difficulty step. A topic needs at least five answers before difficulty can move; 85%+ suggests one step higher and below 55% suggests one step lower. The learner-stage policy always constrains the available difficulties. Active days are counted on UTC calendar days.

## Storage, privacy and production limitations

- School and college profiles are stored in browser `localStorage` for this database-free stage.
- Quiz attempts, analytics, AI usage counters, tutor sessions and video-query rate-limit counters are held in FastAPI process memory and are cleared when the backend restarts. The generated-question draft store is a local JSON file.
- The browser-local learner identifier is not authentication and can be changed or spoofed. Per-learner limits are therefore prototype guardrails, not secure billing, abuse or privacy controls.
- There are no student/parent/teacher accounts, no multi-device synchronisation and no permanent quiz analytics yet. Do not expose this current prototype publicly for children or production classroom use until proper authentication, consent, access controls, content moderation, privacy review, shared rate limiting and deployment controls are implemented.
- All imported school EVS questions and college practice questions are original EcoQuiz practice drafts. They require educator review and are not official board/university exam questions.
- The college 2025 bank is general practice and is not syllabus-mapped. The separate 2022 BCS508 bank is module-mapped to the official syllabus but still contains practice drafts.
- School quiz availability is limited to CBSE Classes 6, 9, 10 and CISCE Classes 9, 10 (English, 2026–27). Karnataka State Board remains profile-only until class-wise EVS content is verified and imported. Other grades are also profile-only.
- SQL/MySQL remains intentionally deferred until the accounts and persistent-progress phase.
- Vite source syntax has been checked, but run `npm install` and `npm run build` locally to verify the full frontend production build.

## Curriculum provenance

Every active school EVS catalogue records source identifiers and source URLs. CBSE/CISCE source-unit ordinals are catalogue identifiers only; they are not invented official chapter numbers. CBSE IX and X refer to the official 2026–27 CBSE Science curriculum environmental content; CISCE IX and X refer to the Council's April 2026 Environmental Science resource material; CBSE Class 6 retains its NCERT/CIET references. The VTU BCS508 catalogue links both the official AIML 2022 scheme and the detailed BCS508 syllabus. Source references support the scope and mapping, while EcoQuiz questions remain original practice drafts.

See `docs/PHASE_9_EVS_ONLY_SCOPE.md` for the EVS-only scope; `docs/PHASE_10_EVS_QUESTION_QUALITY_AND_AGE_ADAPTATION.md`, `docs/PHASE_11_SCHOOL_EVS_CURRICULUM_EXPANSION.md`, and `docs/PHASE_12_COLLEGE_EVS_SCHEME_MAPPING.md` for Phases 10–12; and `docs/PHASE_13_AI_QUESTION_GENERATION.md`, `docs/PHASE_14_AI_EVS_TUTOR.md`, `docs/PHASE_15_YOUTUBE_LEARNING_RESOURCES.md`, and `docs/PHASE_16_PERSONALIZED_LEARNING.md` for Phases 13–16.


## Security hardening

See [`docs/SECURITY_HARDENING_2026_12.md`](docs/SECURITY_HARDENING_2026_12.md) for the latest API security controls and remaining deployment limitations.
