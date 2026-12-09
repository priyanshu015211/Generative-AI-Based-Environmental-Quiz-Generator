# Phase 17 — Accounts, Parent/Educator Access and Database Persistence

## Scope

Phase 17 adds the first persistent account and learner-progress layer to EcoQuiz AI. The product remains EVS-only. Academic profiles identify the learner's school or college context; they do not add unrelated subject banks.

The implementation provides:

- Adult account registration and sign-in for `PARENT` and `EDUCATOR` roles.
- Argon2id password hashing; plaintext passwords are never stored.
- Opaque random authentication cookies. Only SHA-256 token hashes are stored in the database.
- Parent-managed student profiles. Children do not receive direct login credentials in this version.
- Parent-controlled educator sharing, with explicit consent and revocation.
- Educator classrooms, invite codes, and progress views restricted to profiles explicitly shared by a parent.
- Persistent quiz-attempt summaries for the active, parent-selected learner.
- Learner data deletion across database records, generated draft records, and in-memory learning sessions handled by this process.
- SQLite for local development and MySQL 8+ as the intended production relational database.

## Roles and access model

### Parent/guardian

A parent account can:

1. Register and sign in as an adult account.
2. Create and select school or college learner profiles in development mode.
3. View the profiles managed by that parent account.
4. Create an explicit educator-sharing grant for a classroom invitation code.
5. Revoke a previously granted educator-sharing link.
6. Delete a learner profile and associated saved quiz progress.

A parent cannot select or inspect another parent's learner profile.

### Educator

An educator account can:

1. Create and list classrooms.
2. Share a classroom invitation code with a parent/guardian.
3. See only learners linked to that educator's classroom after a parent grants access.
4. View learning progress only while the parent grant is active.
5. Review AI-generated EVS question drafts through the authenticated educator review route.

Educator registration is self-service in this version. It does **not** prove institutional employment or identity. Parents should independently verify an educator before sharing a learner profile.

### Student

There is no direct student login in this version. The parent/guardian creates and selects a learner profile. The selected profile is attached to the parent's authenticated session and used to attribute EVS quiz attempts.

## Database tables

The SQLAlchemy models and MySQL reference DDL cover:

| Table | Purpose |
|---|---|
| `user_accounts` | Parent and educator accounts, roles, password hashes, active and email-verification status |
| `auth_sessions` | Hashed opaque session tokens, expiry, revocation and active learner selection |
| `student_profiles` | Parent-owned school/college learner profile JSON and consent status |
| `educator_classrooms` | Educator-owned classrooms and hashed invitation codes |
| `educator_student_access` | Parent-granted, revocable educator access to a learner profile |
| `quiz_attempts` | Minimal completed EVS quiz results and topic-level result data |
| `consent_audit` | Development attestation and educator-sharing grant/revoke audit events |
| `account_action_tokens` | Hashed one-use email-verification and password-reset tokens with expiry/consumption state (Phase 18) |

The ORM definitions live in `src/database/account_store.py`. The reference MySQL 8+ DDL files are `src/database/migrations/003_phase17_accounts_and_persistence.sql` and Phase 18 `src/database/migrations/004_account_action_tokens.sql`.

## Local development setup — SQLite

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Leave `DATABASE_URL` empty in `.env`. In development/test mode, the application defaults to a file-backed SQLite database at `data/ecoquiz_dev.db`.

Initialize the database and start the API:

```powershell
python -m backend.app.migrate
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Start the frontend in another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` and use the Accounts page. Do not enter real children's personal information in development.

## MySQL 8+ setup

1. Install and secure a MySQL 8+ server. Prefer a private network connection; do not expose the database port publicly.
2. Create a dedicated database and a least-privilege application user. Example SQL (replace the password with a unique strong value):

```sql
CREATE DATABASE ecoquiz_ai
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER 'ecoquiz_app'@'127.0.0.1'
  IDENTIFIED BY 'REPLACE_WITH_A_UNIQUE_STRONG_PASSWORD';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
  ON ecoquiz_ai.* TO 'ecoquiz_app'@'127.0.0.1';

FLUSH PRIVILEGES;
```

3. Put the connection URL in the backend `.env`. URL-encode reserved characters in the password (`@`, `:`, `/`, `#`, `%`, `?`, and similar characters):

```env
DATABASE_URL=mysql+pymysql://ecoquiz_app:URL_ENCODED_PASSWORD@127.0.0.1:3306/ecoquiz_ai?charset=utf8mb4
```

4. Install Python dependencies and initialize the schema:

```powershell
pip install -r requirements.txt
python -m backend.app.migrate
```

5. Confirm the seven Phase 17 tables exist, then start the API:

```powershell
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

The application startup checks the database connection and required tables. Production startup does not automatically create tables.

### Migration warning

`python -m backend.app.migrate` uses SQLAlchemy metadata `create_all()` as an initial bootstrap helper. It creates missing tables but is not a complete schema-versioning or upgrade/downgrade framework. The checked-in SQL files are reference migrations; Phase 18 adds `src/database/migrations/004_account_action_tokens.sql` for hashed, one-use verification and recovery tokens. Back up any production database and review schema changes before applying them. Introduce a formal migration tool (for example, Alembic) before iterative production schema evolution.

## Important environment variables

```env
APP_ENV=development
DATABASE_URL=
ECOQUIZ_SESSION_SECRET=
ECOQUIZ_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
ECOQUIZ_COOKIE_SAMESITE=lax
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM=
ECOQUIZ_PUBLIC_URL=https://your-public-domain.example
```

- `DATABASE_URL`: blank uses SQLite locally; production must specify MySQL.
- `ECOQUIZ_SESSION_SECRET`: generate a stable secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Do not change it on every restart or existing signed anonymous sessions will become invalid.
- `ECOQUIZ_CORS_ORIGINS`: exact frontend origin(s), comma-separated. Do not use `*` with credentials.
- `ECOQUIZ_COOKIE_SAMESITE`: use `lax` for same-site development. A cross-site HTTPS deployment may need `none` plus `Secure` cookies and strict Origin/CSRF protections.

Never commit `.env`, database credentials, API keys, session secrets or educator review tokens.

## Persistence and deletion boundaries

Persisted in the configured database:

- Account email, display name, role, password hash and account status.
- Hashed session tokens, expiry, revocation and selected learner profile.
- Parent-managed learner profile and its development consent status.
- Classrooms, educator access grants and consent audit events.
- Completed quiz result summaries for the active parent-selected learner.

Still process-local or file-based in this version:

- Anonymous quiz activity, active quiz sessions and tutor conversation history are in API memory. The Phase 18 reference deployment is deliberately configured for one API worker until these stores are shared/persistent.
- AI usage and video-query counters use the Phase 18 Redis-backed shared limiter when `REDIS_URL` is configured (required in production); the in-memory implementation is development-only.
- AI question drafts are stored in a local JSON file.
- Gemini-generated YouTube search phrases are not persisted as a video library.

Parent deletion removes the learner's persisted quiz attempts, educator access rows, audit rows, active session selection, generated draft records and in-memory tutor/quiz activity handled by the running API process. This is not a guarantee of erasure from backups, logs, database replicas or externally retained provider records; define retention and backup-erasure procedures before launch.

## Verification

The Phase 17 backend tests cover registration, login, role restrictions, password hashing, parent-owned profile isolation, parent-granted educator access and revocation, quiz-history persistence across API restart, child deletion, and the production child-profile creation gate.

The automated suite uses SQLite. A successful SQLite test run does not prove that a live MySQL server, MySQL permissions, network/TLS configuration or production migration has been tested. Test MySQL in a staging environment before deployment.
