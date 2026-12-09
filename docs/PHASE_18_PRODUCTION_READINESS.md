# Phase 18 — Production Readiness & Deployment

**Status: production deployment scaffold and backend hardening implemented; public child-facing release remains blocked.**

This phase separates code changes that can be verified in the repository from operational, legal and provider work that requires real services, credentials, evidence and accountable human review. Do not mark a blocked release gate complete because a local test passes.

## Implemented in this phase

- Replaced the deprecated FastAPI startup event hook with a lifespan startup routine.
- Added liveness (`/api/health/live`) and dependency-aware readiness (`/api/health/ready`) endpoints. `/api/health` remains as a compatibility liveness endpoint.
- Added a 512 KiB API request-body ceiling.
- Added exact production `TrustedHostMiddleware` host allowlisting, matched HTTPS CORS-origin validation, `Permissions-Policy` and production HSTS response headers; the Nginx edge configuration adds CSP, no-sniff, frame and referrer protections.
- Enforced MySQL (PyMySQL driver) rather than SQLite when `APP_ENV=production`.
- Added a Redis-backed atomic daily quota counter for learner/session, IP and global budgets. Quota keys hash identifiers; a Redis failure returns HTTP 503 rather than bypassing the controls. The in-process limiter remains development-only. The reference API container runs one worker because active quiz/tutor state is still process-local; do not scale it horizontally yet.
- Production startup now requires a configured Gemini key, Redis URL, SMTP host/port/from and HTTPS public URL, stable session secret, exact HTTPS CORS origins and exact trusted hostnames, and checks Redis and the already-migrated MySQL schema.
- Added non-root backend and static frontend Docker images, a single-host Compose reference stack with isolated data networking, an Nginx reverse-proxy config, and explicit health checks.
- Added CI jobs for backend tests, Python compilation, Python dependency auditing, frontend production build and npm dependency auditing, plus real Redis and MySQL service-integration jobs.
- Added MySQL backup and restore scripts with restrictive local file permissions and checksum verification.
- Added SMTP-backed account email verification and password recovery with SHA-256 token hashes, single-use consumption, expiry, and session revocation after password reset. Production account creation sends verification email and production login rejects unverified accounts.
- Preserved the fail-closed child profile gate: production child creation remains disabled until a compliant verifiable parental-consent process is integrated. Development consent remains `DEV_ATTESTED_NOT_VERIFIED`.

## Verification completed in the build environment

| Check | Result | Notes |
|---|---|---|
| Backend unit/integration tests | 194 passed, 2 skipped locally | SQLite test configuration; the two optional integration tests require real Redis/MySQL services and are configured as separate CI jobs |
| Python module compilation | Passed locally | `python -m compileall -q backend src scripts` |
| Frontend Vite production build | Not verified locally | npm registry was unavailable and no `package-lock.json` exists; JSX/JS parser syntax checks passed, but CI Vite build/audit remains pending and a committed lockfile is still required for reproducible releases |
| Docker image builds / Compose validation | YAML parsed; Docker build not verified | Docker CLI/daemon unavailable in the build environment |
| MySQL integration | Real-service test added to CI; not run locally | The optional local test was skipped because no MySQL service is available; CI provisions MySQL 8.4 for schema/auth/learner/quiz persistence smoke testing. Production-equivalent grants/TLS still require staging validation |
| Redis integration | Real-service test added to CI; not run locally | The optional local test was skipped because no Redis service is available; CI provisions Redis and runs the Lua quota integration test |
| Dependency scans | Configured in CI; results pending | `pip-audit` and `npm audit --audit-level=high` are configured in CI; there is no successful CI run in this workspace |
| Browser end-to-end tests | Not run | Requires installed browser automation and a running full stack |
| Live deployment | Not performed | Requires domain, HTTPS ingress, cloud credentials and operator approval |

## Release gates — do not bypass

| Gate | Current state | What is required |
|---|---|---|
| Live MySQL validation | BLOCKED | Apply reviewed schema, exercise account/quiz persistence, verify least-privilege grants and TLS in staging |
| Email verification | PARTIAL | SMTP delivery, one-use token storage/expiry, resend endpoint and UI are implemented. Configure a real provider/domain, verify delivery/retries/bounces and add monitoring in staging |
| Password recovery | PARTIAL | One-use 20-minute reset tokens, generic account-enumeration-resistant request response, email link and global session revocation implemented. Verify SMTP delivery and abuse monitoring in staging |
| Verifiable parental consent | BLOCKED | Select a legally reviewed provider/process, verify the adult, record evidence and withdrawal, and test the whole flow. A checkbox or `DEV_ATTESTED_NOT_VERIFIED` is not enough |
| Educator/institution verification | BLOCKED | Verify identity and institutional authority before educator access to child data; self-registered educator accounts are not verified |
| Shared rate limit production proof | PARTIAL | Redis code is present; run integration, multi-worker concurrency and outage tests against a real Redis deployment |
| Backups and recovery | PARTIAL | Scripts are present; schedule encrypted off-host backups, retention, alerting and documented restore drills |
| Monitoring / incident response | BLOCKED | Configure centralized redacted logs, error/latency metrics, uptime alerts, on-call ownership and incident runbooks |
| Child privacy and safety | BLOCKED | Complete legal/privacy review, data minimisation, retention/erasure plan, provider assessment, content safeguarding and independent security review |
| Reproducible frontend install | BLOCKED | Generate and commit `frontend/package-lock.json`, then use `npm ci` in CI and the frontend image build |
| Deployment | PARTIAL | Compose and Docker deployment scaffold is present; image builds, TLS ingress, secrets, managed storage, staging and rollback must be completed |

**Do not launch as a child-facing public service** until every child-data gate above is independently satisfied. A production API process can start after infrastructure configuration, but that is not a certification of legal compliance or child-safety readiness. Child profile creation remains hard-disabled in production in this codebase.

## Required production environment

Copy `.env.production.example` to `.env.production`, replace every placeholder and provide strong unique secrets. The Compose reference expects `DB_PASSWORD`, `MYSQL_ROOT_PASSWORD`, `REDIS_PASSWORD`, `ECOQUIZ_SESSION_SECRET`, `ECOQUIZ_CORS_ORIGINS`, `ECOQUIZ_ALLOWED_HOSTS`, `GEMINI_API_KEY`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM` and `ECOQUIZ_PUBLIC_URL`; provide `SMTP_USER` and `SMTP_PASSWORD` when required by the provider. `ECOQUIZ_ALLOWED_HOSTS` must contain exact hostnames without schemes, paths or wildcards. Use URL-safe values for the database and Redis passwords so Compose can safely construct their connection URLs. Set `BACKUP_GPG_RECIPIENT` and provision the corresponding GPG key before scheduling backups.

Generate a session secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Configure the exact public HTTPS frontend origin in `ECOQUIZ_CORS_ORIGINS` and the corresponding exact hostname in `ECOQUIZ_ALLOWED_HOSTS`. Do not use `*`, localhost, an unencrypted origin, or a user-controlled preview domain in production.

## Single-host reference deployment

1. Provision a hardened Linux host and configure an external TLS ingress/reverse proxy. The Compose frontend binds only to `127.0.0.1:8080`; never expose the application over plain public HTTP.
2. Configure `.env.production` with secrets from a secret manager. Do not commit the file or paste its contents into support requests. The Compose stack isolates MySQL and Redis on an internal data network; only the API joins that network, while the web proxy has no direct database/cache network access.
3. Review the default Docker subnet ranges for conflicts with the host network. Build and start the containers:

   ```bash
   docker compose --env-file .env.production -f compose.production.yaml config
   docker compose --env-file .env.production -f compose.production.yaml build
   docker compose --env-file .env.production -f compose.production.yaml up -d
   ```

4. Apply/review the account schema before enabling traffic, including `src/database/migrations/004_account_action_tokens.sql` for an existing Phase 17 database. For a new database, run the documented migration/bootstrap process in `docs/PHASE_17_ACCOUNTS_PARENT_EDUCATOR_MYSQL.md` from a controlled one-off job. Do not run schema bootstrap automatically on production startup.
5. Verify `GET /api/health/live` and `GET /api/health/ready` through the HTTPS ingress. Confirm the readiness payload reports MySQL and Redis healthy.
6. Run smoke tests for registration/login, parent isolation, educator access boundaries, quiz completion, analytics persistence, Gemini question generation, tutor calls and YouTube phrase fallback using synthetic test data only.
7. Confirm backups and a restore drill, monitoring alerts, log redaction, security scans, TLS renewal, deployment rollback and secret-rotation procedures before inviting external testers.

The Compose stack places MySQL and Redis on an internal-only data network that only the API joins; the web proxy cannot connect directly to either service. Configure the external TLS ingress to overwrite or safely normalize forwarded client-IP headers, then configure the Nginx real-IP trust list for only the ingress proxy addresses before relying on IP-based quotas. Never trust arbitrary client-supplied forwarding headers.

The API container is intentionally configured for one Uvicorn worker. Do not increase workers or API replicas until active quiz sessions, tutor conversation history, anonymous analytics and draft storage are migrated to shared durable storage and verified across workers. Redis currently shares only the AI/video quota counters.

The Compose file is a reference stack, not an automatically secure managed service. Its MySQL/Redis traffic uses an isolated single-host Docker network; it is not a substitute for TLS-enabled managed services on separate hosts or a multi-zone architecture. For a larger or multi-zone production system, use managed MySQL/Redis with TLS and private networking, durable object storage for generated drafts, a managed ingress and centralized monitoring.

## Database backups

Provision the backup host with `gpg` and the approved recipient public key. Set `BACKUP_GPG_RECIPIENT`, `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD` and `BACKUP_DIR`, then run `scripts/backup_mysql.sh`. The script gzip-compresses and GPG-encrypts the dump before it is written as a final backup, then writes a checksum; files are mode `0600`. The restore host needs the matching private key in its GPG keyring. The restore script requires an explicit `RESTORE` confirmation and verifies the checksum when present.

## Operational and legal caveats

- Email verification and password recovery are now implemented using generic SMTP and short-lived one-use tokens. Do not enable real accounts until a real provider/domain is configured and verified, delivery/retry/bounce monitoring is tested, and account abuse controls are reviewed.
- Educator self-registration does not validate school employment or identity. Keep educator access disabled for child data until institution verification is operational.
- The current consent implementation is development-only. Never change the production child-profile block to a boolean flag or self-attestation.
- Gemini and YouTube queries must not include learner names, email addresses, school identifiers or other identifying data. Review Google provider terms, retention, regional processing and child-related conditions before launch.
- Database backups, logs and provider systems may retain information after in-app profile deletion. The retention/erasure policy must cover those copies.
- Obtain qualified legal review of Indian data-protection obligations and applicable commencement dates for the actual launch. This technical checklist is not legal advice or a compliance certificate.
