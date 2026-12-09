# EcoQuiz AI

**An EVS-only learning and assessment platform for school and college learners.**

EcoQuiz AI uses a student's school board/class or college programme/semester as learning context, but the active learning domain is strictly Environmental Studies (EVS), Environmental Education, Environmental Science, and related environmental topics.

The platform uses a React + JavaScript frontend and a Python + FastAPI backend. Curriculum and approved question-bank content remain versioned JSON files. Phase 17 adds SQLAlchemy-backed parent/educator accounts, guardian-managed learner profiles, educator access grants and persistent quiz analytics. Local development defaults to SQLite; production requires MySQL and an applied schema migration.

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
- AI EVS question generation through the Google Gemini API using structured JSON output. Generated questions are saved separately as review-required drafts and never enter the active question bank automatically.
- Topic- and learner-stage-scoped EVS tutor conversations through the Google Gemini API.
- Gemini-assisted, age-aware YouTube search phrases with direct YouTube search links. No YouTube Data API key is required; external results still require adult/educator review before recommending them to children.
- Independent navigation pages for Academic Profile, School EVS, College EVS, EVS Question Bank, EVS Quiz Studio, AI Question Generator, EVS Tutor, Learning Videos, Personalised Learning Path, Performance and Accounts & Family, with shared Back and Home controls.
- Parent/guardian and educator accounts with Argon2id password hashes and opaque, hashed server-side login sessions.
- Parent-managed learner profiles (no direct child login or child email collection in this MVP); parents can select a child, delete their profile and associated learning data, and explicitly grant/revoke educator access.
- Educator classrooms use one-time invitation codes. Educators can see only learners whose parent/guardian granted access, view shared progress and review AI-generated EVS drafts.
- Quiz analytics persist for an authenticated parent's active learner profile. Anonymous visitor progress remains process-local.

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
│   ├── ai_generation/            # Google Gemini API and JSON draft review store
│   ├── analytics/                # EVS analytics and rule-based learning plans
│   ├── chatbot/                  # Topic-scoped EVS tutor sessions
│   ├── curriculum/               # EVS catalogue, quality and mapping services
│   ├── student_profile/          # School and college profile validation
│   ├── authentication/           # Account-related package namespace
│   ├── database/                 # SQLAlchemy account store and MySQL migrations
│   └── video_recommendation/     # Gemini search-phrase generation + YouTube links
├── backend/app/migrate.py        # Idempotent account-schema bootstrap
├── deploy/                       # Nginx reverse-proxy configuration
├── scripts/                      # MySQL backup/restore helpers
├── compose.production.yaml       # Single-host Docker Compose reference stack
├── backend.Dockerfile            # Non-root FastAPI image
├── frontend.Dockerfile           # Vite build + Nginx static image
├── tests/
├── docs/                         # Phase 9–17 implementation notes
└── legacy/                       # Retired non-EVS material, not served by active APIs
```

## API overview

| Endpoint | Purpose |
|---|---|
| `GET /api/health` / `GET /api/health/live` | API liveness probe |
| `GET /api/health/ready` | Database and rate-limit dependency readiness probe |
| `POST /api/auth/register` | Register a parent/guardian or educator account |
| `POST /api/auth/login` / `POST /api/auth/logout` | Start/revoke opaque HttpOnly account sessions |
| `GET /api/auth/me` | Return the signed-in account and selected learner context |
| `POST /api/parent/children` / `GET /api/parent/children` | Create/list guardian-managed learner profiles |
| `POST /api/parent/children/{id}/select` / `DELETE /api/parent/children/{id}` | Select or erase a learner profile and its saved activity |
| `POST/GET/DELETE /api/parent/children/{id}/educator-access` | Grant, list or revoke parent-controlled educator access |
| `POST/GET /api/educator/classrooms` | Create/list educator classrooms (invite code displayed once) |
| `GET /api/educator/classrooms/{id}/students` | List learners explicitly linked by parents |
| `GET /api/educator/students/{id}/progress` | View a linked learner's EVS progress |
| `GET /api/educator/question-drafts/review-queue` | Educator-account review queue for AI question drafts |
| `GET /api/education/options` | School-board and college-profile choices plus loaded EVS coverage |
| `GET /api/curriculum` | VTU AIML 2025 profile context (programme, semesters and pathways) |
| `GET /api/evs/options` | EVS-only topics, question counts, source notes and profile-specific availability |
| `POST /api/profile/school` | Validate and return a school profile and its EVS coverage status |
| `POST /api/profile` | Validate VTU AIML 2022/2025 profile context using `scheme_code` |
| `POST /api/quiz/evs` | Create a school- or college-profile EVS quiz |
| `POST /api/quiz/{quiz_id}/submit` | Submit a quiz and reveal review feedback |
| `GET /api/analytics/summary` | Return learner-scoped EVS performance summary |
| `GET /api/ai/status` | Report Gemini, YouTube search and educator review configuration (never returns keys) |
| `POST /api/ai/questions/generate` | Generate topic-scoped EVS question drafts (Gemini key required) |
| `GET /api/ai/question-drafts` | List local JSON drafts for the authenticated active learner or anonymous browser session; client learner IDs are not used |
| `GET /api/ai/question-drafts/review-queue` | Educator-only pending review queue (`X-Educator-Token`) |
| `POST /api/ai/question-drafts/{draft_id}/{question_id}/review` | Educator-only approve/reject decision; approved drafts still require controlled manual export |
| `POST /api/ai/tutor/chat` | Topic- and learner-stage-scoped EVS tutor conversation (Gemini key required) |
| `POST /api/videos/recommendations` | Generate a Gemini-assisted YouTube search phrase (no YouTube Data API key required) |
| `GET /api/learning/plan` | Return topic/concept priorities, recent accuracy trend and advisory next difficulty |

Legacy non-EVS question-bank and quiz endpoints return `410 Gone` and are not part of the active application flow.

## Run locally on Windows

### 1. Backend

From the project root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Leave DATABASE_URL blank for local SQLite development, or set it to MySQL.
# Add API keys only on the backend machine when you need AI/video features.
python -m backend.app.migrate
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

- `GEMINI_API_KEY`: enables AI EVS question generation, the EVS tutor and Gemini-generated YouTube search phrases. The backend calls the Google Gemini `generateContent` API. `GEMINI_MODEL` defaults to `gemini-3.8-flash`.
- `EDUCATOR_REVIEW_TOKEN`: legacy operator token for the original draft-review endpoints. Prefer the new authenticated educator review routes. Never put this value in the React app or expose it to students.
- `ECOQUIZ_DRAFTS_PATH`: optional path override for the local JSON question-draft store.

### AI question generation and review

Question generation is constrained to the selected EVS topic, learner stage, available concepts, curriculum scope notes and source metadata (source titles/URLs). The current integration does **not** retrieve or read complete textbooks/PDFs from those URLs; it is topic/context-scoped, not a full-text RAG pipeline. The application validates output structure, selected concepts, format, answer-option consistency and requested difficulty. Validation does not prove factual correctness.

All generated questions are stored in `data/ai_generated/question_drafts.json` and remain `AI_DRAFT_REVIEW_REQUIRED`. Students can download their draft JSON. An authenticated educator account can use the educator review queue and approve/reject questions. The legacy `EDUCATOR_REVIEW_TOKEN` endpoints remain for operator use. An approved draft is marked `APPROVED_FOR_MANUAL_EXPORT`; it is **not** automatically placed into the active quiz bank. Review actions include the educator account identifier, but a full institutional educator-verification workflow remains future work.

### EVS tutor

The tutor is scoped to one imported EVS topic and uses the learner-stage prompt guidance. It receives curriculum metadata and reference URLs, not the complete referenced textbook pages. Tutor messages and sessions remain in API memory; they disappear on backend restart. Do not enter names, addresses, phone numbers, school identifiers or other personal information in tutor messages. The API limits message length and caps session history, but these prototype controls are not a complete child-safety or abuse-prevention system.

### YouTube recommendations

The backend optionally asks Gemini to create one concise, age-aware search phrase from the selected EVS topic and the learner's academic context. EcoQuiz then opens an ordinary YouTube search URL. It does not call the YouTube Data API, retrieve video metadata, create thumbnails, rank individual videos or claim to verify video content. No `YOUTUBE_API_KEY` or Google Cloud YouTube project is required. If `GEMINI_API_KEY` is unavailable or Gemini cannot respond, the service uses a deterministic search phrase instead. Video-query generation is limited to eight requests per signed browser session, 20 per client IP and 80 per API process per UTC day. YouTube search results can include inaccurate, promotional or unsuitable material; parent/educator review is required before recommending videos to children.

### Personalised learning

The learning plan is deterministic and rule-based, not a trained AI prediction model. It uses completed EVS attempts to summarise topic and concept accuracy, highlight focus topics, show a recent trend and suggest one allowed difficulty step. A topic needs at least five answers before difficulty can move; 85%+ suggests one step higher and below 55% suggests one step lower. The learner-stage policy always constrains the available difficulties. Active days are counted on UTC calendar days.

## Phase 18 operations and deployment

Phase 18 adds Redis-backed atomic daily limits, SMTP email verification/password recovery, one-use account tokens, dependency-aware readiness checks, request-size and host protection, stricter production database validation, Docker images, an Nginx edge configuration, CI, and encrypted MySQL backup/restore scripts. See [`docs/PHASE_18_PRODUCTION_READINESS.md`](docs/PHASE_18_PRODUCTION_READINESS.md) for the deployment runbook and remaining release gates, and [`docs/PHASE_18_HANDOFF.md`](docs/PHASE_18_HANDOFF.md) for grouped Git commits and staging steps.

Production startup requires MySQL, Redis, Gemini, SMTP account-email delivery, a stable session secret and exact HTTPS CORS/host allowlists. The Compose example binds the web service to loopback so a TLS ingress/reverse proxy must sit in front of it. Do not expose the Compose MySQL or Redis services publicly.

**Child-facing public launch is still blocked.** Email verification and password recovery are implemented with expiring, one-use tokens delivered via SMTP; tokens are placed in URL fragments so they are not sent in HTTP requests or ordinary access logs. A real SMTP provider/domain still must be configured and tested. Educator/institution verification is not implemented; child-profile creation and learner workflows remain disabled in production pending a verifiable parental-consent process, educator verification and legal/privacy review.

## Accounts, database setup and privacy limitations

### Database configuration

- Local development defaults to a file-backed SQLite database at `data/ecoquiz_dev.db` when `DATABASE_URL` is blank.
- For MySQL 8+, create the database and a least-privilege application user, then set `DATABASE_URL`, for example: `mysql+pymysql://ecoquiz_app:URL_ENCODED_PASSWORD@127.0.0.1:3306/ecoquiz_ai?charset=utf8mb4`.
- Run `python -m backend.app.migrate` to create/update the SQLAlchemy account tables, including Phase 18 action-token storage. The checked-in MySQL reference migrations are `src/database/migrations/003_phase17_accounts_and_persistence.sql` and `src/database/migrations/004_account_action_tokens.sql`.
- Production startup requires `APP_ENV=production`, a stable 48+ character `ECOQUIZ_SESSION_SECRET`, exact `ECOQUIZ_CORS_ORIGINS` and `ECOQUIZ_ALLOWED_HOSTS` allowlists and a reachable database with the required tables already created. Production does not auto-create tables.
- The migration helper uses SQLAlchemy metadata `create_all` for initial bootstrap; it is not a full schema-versioning system. Review/back up before migrations and use versioned migrations for future schema changes.

### Account and learner model

- Account roles currently are `PARENT` and `EDUCATOR`. Children do not receive direct login credentials in this MVP. A parent/guardian creates a learner profile with a display name/nickname and academic profile; no child email or date of birth is collected.
- Passwords are stored using Argon2id hashes. Login sessions use random opaque cookies with `HttpOnly`, configured `SameSite`, production `Secure`, server-side hashed token storage and expiry/revocation.
- Parent/guardian accounts can create/select/delete learner profiles. Deleting a learner removes the associated quiz history, educator links, generated question drafts and in-memory tutor/quiz sessions.
- Educators create classrooms and share invitation codes. A parent must explicitly grant access to a specific classroom; educators can only see linked learner profiles and their saved progress. Parents can revoke access.
- Educator account registration is self-service and does not establish institutional employment/identity verification. Parents should verify an educator independently before sharing a learner profile.

### Child privacy and consent gate

- Local development supports an explicit `DEVELOPMENT_ATTESTATION` solely for testing. Every such learner profile is marked `DEV_ATTESTED_NOT_VERIFIED`; this is **not** verifiable parental consent and must not be represented as legally sufficient.
- Child-profile creation is blocked when `APP_ENV=production` because no verifiable parental-consent identity provider has been integrated. Production sign-in rejects accounts until their email address has been verified through the Phase 18 email-token flow.
- India's DPDP Act/Rules include a verifiable parental-consent framework for processing children's personal data, but commencement is phased. The Gazette notification G.S.R. 846(E) dated 13 November 2025 schedules Rules 3, 5–16, 22 and 23 eighteen months after publication; Rule 10 (verifiable parental consent) is within that group and is therefore scheduled for 13 May 2027 on the printed Gazette date, subject to later official changes. The Act has a separate phased commencement notification. This application blocks production child-profile creation as a precaution until an appropriate verifier and legal review are completed. See the official [MeitY/PIB summary](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2190655&lang=1&reg=3) and [Gazette notification](https://egazette.gov.in/WriteReadData/2025/267650.pdf).
- This phase is a development implementation, not a certification of DPDP compliance. No real child data should be entered into local development profiles.

### Persistence scope and remaining limitations

- Account credentials, auth sessions, parent-managed learner profiles, consent/share audit entries and completed quiz analytics for an active parent-selected learner are persisted in the configured database.
- Anonymous visitor analytics, active quiz sessions and Gemini tutor conversation history remain process-local. AI usage and YouTube query limits use the shared Redis limiter when `REDIS_URL` is configured (production requires it); development falls back to process-local counters. AI-generated question drafts remain in a local JSON file on the mounted `ai_drafts` volume (and are purged when the parent deletes that learner profile). The reference container therefore runs one API worker. Do not scale API workers or replicas until active quiz/tutor state and draft storage are moved to shared durable services.
- Real SMTP provider validation/delivery monitoring, MFA, institutional educator verification, external verifiable parental-consent provider integration, full tutor-chat persistence, active quiz-session persistence, backups/restore scheduling, encryption-key management and centralized security monitoring are not yet complete. Redis-backed AI usage quotas are implemented, but real Redis multi-worker/concurrency/failover testing is still required.
- MySQL must be configured with private network access, TLS where available, least-privilege credentials, backups and restricted access. Never commit `DATABASE_URL` or `.env`.
- All school/college question content remains original EcoQuiz practice material requiring educator review; it is not official board/university exam content.
- Vite source syntax has been checked, but run `npm install` and `npm run build` locally to verify the full frontend production build.

## Curriculum provenance

Every active school EVS catalogue records source identifiers and source URLs. CBSE/CISCE source-unit ordinals are catalogue identifiers only; they are not invented official chapter numbers. CBSE IX and X refer to the official 2026–27 CBSE Science curriculum environmental content; CISCE IX and X refer to the Council's April 2026 Environmental Science resource material; CBSE Class 6 retains its NCERT/CIET references. The VTU BCS508 catalogue links both the official AIML 2022 scheme and the detailed BCS508 syllabus. Source references support the scope and mapping, while EcoQuiz questions remain original practice drafts.

See `docs/PHASE_9_EVS_ONLY_SCOPE.md` for the EVS-only scope; `docs/PHASE_10_EVS_QUESTION_QUALITY_AND_AGE_ADAPTATION.md`, `docs/PHASE_11_SCHOOL_EVS_CURRICULUM_EXPANSION.md`, and `docs/PHASE_12_COLLEGE_EVS_SCHEME_MAPPING.md` for Phases 10–12; and `docs/PHASE_13_AI_QUESTION_GENERATION.md`, `docs/PHASE_14_AI_EVS_TUTOR.md`, `docs/PHASE_15_YOUTUBE_LEARNING_RESOURCES.md`, and `docs/PHASE_16_PERSONALIZED_LEARNING.md` for Phases 13–16.


## Security hardening

See [`docs/SECURITY_HARDENING_2026_12.md`](docs/SECURITY_HARDENING_2026_12.md) for the latest API security controls and remaining deployment limitations.


See `docs/PHASE_17_ACCOUNTS_PARENT_EDUCATOR_MYSQL.md` for the account and persistence implementation, API roles, MySQL setup and production gates.
