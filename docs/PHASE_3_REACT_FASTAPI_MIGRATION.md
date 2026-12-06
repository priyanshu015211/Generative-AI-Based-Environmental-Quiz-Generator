# Phase 3 — React + FastAPI migration

## Decision

EcoQuiz AI now uses a JavaScript React frontend and a Python FastAPI backend. Streamlit is no longer the primary application interface. The previous Streamlit files are retained under `legacy/streamlit/` as historical reference only.

## Current structure

- `frontend/`: Vite + React + JavaScript user interface.
- `backend/app/`: FastAPI application, request models, and API routes.
- `src/`: reusable Python curriculum, profile, question-selection, and validation logic retained from the existing implementation.
- `data/`: local JSON curriculum catalogue and sample question bank.
- `tests/`: Python unit tests and API integration tests.
- `src/database/`: previously prepared SQL documents remain deferred and are not connected to the app.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | API health check |
| GET | `/api/curriculum` | Programme, scheme, source, available semesters and pathways |
| GET | `/api/curriculum/semesters/{semester}/courses` | Courses for a semester and pathway |
| POST | `/api/profile` | Validate and build a student academic profile |
| GET | `/api/quiz/options` | Available topics, formats, difficulties and counts |
| POST | `/api/quiz` | Create a quiz without revealing correct answers |
| POST | `/api/quiz/{quiz_id}/submit` | Score answers and return explanations |

## Local development

### 1. Python API

From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs: `http://127.0.0.1:8000/docs`.

### 2. React frontend

Open a second PowerShell terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

Vite proxies `/api` requests to the local FastAPI server at `http://127.0.0.1:8000`.

### 3. Tests and production build

From the repository root:

```powershell
pytest -q
```

From `frontend/`:

```powershell
npm run build
```

## Data and privacy boundaries

- Curriculum and question content are read from local JSON files.
- The student profile is stored in browser `localStorage` only. It is not sent to a persistence layer or database.
- Active quiz attempts are held in FastAPI process memory. Restarting the backend clears active quiz attempts.
- Correct answers and explanations are not sent to the browser when a quiz is created; they are returned after submission.
- The environmental question bank is not yet mapped to VTU AIML course codes, semesters, subjects, or topics.
- The current VTU catalogue covers course-level scheme data for Semesters III–VIII only. First-year semesters and detailed unit/topic syllabi are not represented.
- AI question generation, AI tutoring, YouTube recommendations, long-term progress tracking, authentication, and SQL/MySQL are not part of this migration yet.

## Follow-up work

1. Add subject/chapter-level curriculum data from verified sources.
2. Map approved questions to curriculum concepts.
3. Add quiz attempt history and concept-level performance.
4. Integrate an AI tutor and grounded question generation.
5. Introduce accounts and a persistence layer only after the workflows stabilise.
