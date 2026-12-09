# EcoQuiz AI — Phase 18 handoff

This handoff is based on the Gemini-integrated Phase 17 repository snapshot. Keep Gemini as the single provider for question generation, EVS tutoring and YouTube search phrasing. Do not copy the older pre-migration OpenAI configuration over these files.

## What changed

- Production-only startup requirements: stable 48+ character session secret, exact HTTPS CORS origins, exact trusted host allowlist, Gemini API key, MySQL schema and Redis availability.
- Liveness and dependency-aware readiness endpoints: `/api/health/live` and `/api/health/ready`.
- Redis-backed atomic shared daily budgets for AI and YouTube requests. A Redis outage returns `503` rather than bypassing controls.
- Production database configuration rejects SQLite.
- Added SMTP-backed account email verification, resend and password recovery with hashed one-use expiring tokens; password reset revokes every existing account session.
- Request-size, browser-origin, security-header and trusted-host protections.
- Dockerfiles, Nginx reverse proxy, isolated MySQL/Redis data network and Compose reference deployment.
- Single Uvicorn worker in the reference deployment. Active quiz sessions, tutor conversations and anonymous analytics still use process memory; do not scale API workers/replicas until those stores are migrated to shared persistence.
- CI backend/frontend checks, dependency audit jobs, real Redis integration test and real MySQL integration test.
- Encrypted MySQL backup and guarded restore scripts.

## Local verification in the build workspace

- `pytest -q`: 194 passed, 2 skipped.
- `python -m compileall -q backend src scripts`: passed.
- Compose and GitHub Actions YAML parse: passed.
- The two skipped tests require live Redis and MySQL; CI jobs now provision those services and run them.
- Frontend build and Docker image build were not run: package registry access and Docker are unavailable in the build workspace. No `frontend/package-lock.json` exists yet. Create and commit that lockfile, then switch CI and the frontend Dockerfile to `npm ci` before calling builds reproducible.
- No live staging database, production Redis, browser E2E suite, domain, TLS ingress, monitoring account or deployment credentials were available. Deployment and external/legal gates remain incomplete.

## Safety / launch gates

- Production child-profile creation remains hard-disabled until a legally reviewed verifiable parental-consent process is integrated and tested. `DEV_ATTESTED_NOT_VERIFIED` is not consent verification.
- Production sign-in remains blocked for accounts without verified email. Email verification/password recovery code is implemented, but must be tested against a real SMTP provider/domain before production use.
- Educator institutional/identity verification is not implemented. Do not grant educators access to real child data.
- Complete DPDP and child-safety/privacy review, provider review, retention/erasure design, monitoring, backup scheduling and restore drills before public child-facing use.
- Treat this repository as a hardened deployment scaffold, not as an already deployed or legally certified service.

## Suggested PowerShell commit sequence

Run from the root of the user's Git clone after copying this complete repository snapshot into it. The ZIP supplied with this handoff does not contain `.git`, so it cannot preserve branch history or create commits on the user's behalf.

### Commit 1 — backend account security and production guards

```powershell
git add backend/app/main.py backend/app/schemas.py src/database/account_store.py src/database/migrations/004_account_action_tokens.sql src/security/__init__.py src/security/redis_rate_limit.py src/notifications/__init__.py src/notifications/email_service.py requirements.txt tests/test_phase18_operations.py tests/test_phase18_redis_integration.py tests/test_phase18_mysql_integration.py
git commit -m "feat(auth): add verified account flows and production safeguards"
```

### Commit 2 — verification and recovery UI

```powershell
git add frontend/src/App.jsx frontend/src/api.js frontend/src/pages/Accounts.jsx
git commit -m "feat(frontend): add email verification and password recovery"
```

### Commit 3 — container and network deployment

```powershell
git add backend.Dockerfile frontend.Dockerfile compose.production.yaml deploy/nginx/default.conf .dockerignore .env.example .env.production.example .gitignore
git commit -m "build(deploy): add isolated Docker Compose production stack"
```

### Commit 4 — continuous integration and dependency checks

```powershell
git add .github/workflows/ci.yml .github/dependabot.yml
git commit -m "ci: test MySQL Redis and audit project dependencies"
```

### Commit 5 — encrypted database operations

```powershell
git add scripts/backup_mysql.sh scripts/restore_mysql.sh
git commit -m "feat(ops): add encrypted MySQL backup and restore scripts"
```

### Commit 6 — phase documentation and runbook

```powershell
git add README.md docs/SECURITY_HARDENING_2026_12.md docs/CHILD_PRIVACY_AND_PRODUCTION_GATES.md docs/PHASE_15_YOUTUBE_LEARNING_RESOURCES.md docs/PHASE_17_ACCOUNTS_PARENT_EDUCATOR_MYSQL.md docs/PHASE_18_PRODUCTION_READINESS.md docs/PHASE_18_HANDOFF.md
git commit -m "docs(ops): document Phase 18 readiness gates and release runbook"
```

### Verify and push

```powershell
pytest -q
python -m compileall -q backend src scripts
git status
git log -5 --oneline
git push origin main
```

Replace `main` with the active branch if necessary. Never stage the real `.env` or `.env.production` files.

## First staging run

1. Generate secrets and populate `.env.production` from `.env.production.example` using a secret manager.
2. Set `ECOQUIZ_ALLOWED_HOSTS` to exact public hostnames and make every HTTPS `ECOQUIZ_CORS_ORIGINS` hostname appear in that list.
3. Review Docker subnet conflicts and configure a trusted TLS ingress. Configure the Nginx real-IP trust list for only the ingress proxy's actual addresses before using IP-based quotas.
4. Add `frontend/package-lock.json`, change frontend CI/image install to `npm ci`, then verify all CI jobs pass.
5. Run `docker compose --env-file .env.production -f compose.production.yaml config`, build and start the stack, apply the reviewed Phase 17 schema, and verify `/api/health/ready`.
6. Run the documented synthetic-data smoke tests, real Redis concurrency/outage tests, MySQL persistence checks, backup/restore drill and browser end-to-end tests.
7. Keep child-facing functionality disabled until all privacy, consent, email and educator verification gates are completed.
