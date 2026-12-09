# EcoQuiz AI Security Hardening

## Changes in this update

- Learner identity is now derived from a signed `HttpOnly` cookie (`ecoquiz_session`), not from caller-controlled `learner_id` query parameters or JSON fields. The legacy request field remains accepted only for compatibility and is ignored for identity decisions.
- Analytics, AI draft listing, learning plans, tutor sessions, quiz creation, and quiz submission are scoped to the signed browser session. A quiz cannot be submitted from a different browser session.
- Cookies use `SameSite=Lax` by default and are `Secure` in production. `ECOQUIZ_COOKIE_SAMESITE=none` is available only for cross-site HTTPS deployments.
- Production startup requires a stable `ECOQUIZ_SESSION_SECRET` of at least 48 characters and explicit exact CORS origins. Wildcard CORS is rejected because credentialed cookies are enabled.
- AI usage and YouTube search limits have per-session, per-client-IP and global daily budgets. With `REDIS_URL`, these counters are shared and atomically updated across workers; development without Redis uses process-local counters.
- API responses containing session-scoped data are marked `Cache-Control: no-store`.
- Duplicate root Streamlit entrypoints and compiled Python cache files have been removed; the historical Streamlit copies remain under `legacy/streamlit/`.

## Configure local development

Copy `.env.example` to `.env`. A session secret is optional in development; when omitted, the backend generates an ephemeral key on startup. Restarting the backend invalidates anonymous sessions, consistent with the existing in-memory data model.

## Production settings

Set at minimum:

```env
APP_ENV=production
ECOQUIZ_SESSION_SECRET=<random secret with at least 48 characters>
ECOQUIZ_CORS_ORIGINS=https://your-exact-frontend-domain.example
ECOQUIZ_COOKIE_SAMESITE=lax
```

Use `ECOQUIZ_COOKIE_SAMESITE=none` only when the frontend and API are genuinely cross-site and both use HTTPS. The cookie will then be `Secure`.

Do not accept wildcard CORS origins. Do not pass arbitrary forwarded-IP headers through to the app; configure the ASGI server to trust forwarded headers only from the known reverse proxy.

## Remaining security limitations

- This signed cookie is pseudonymous browser isolation, not login or authentication. Clearing cookies creates a new anonymous learner session; it does not provide cross-device account identity.
- Redis-backed rate counters are shared across workers when `REDIS_URL` is configured and fail closed when Redis is unavailable. Active quiz sessions, tutor conversation history and anonymous visitor analytics remain in process memory. The reference deployment intentionally uses one API worker; do not add workers/replicas until these session stores are moved to shared durable storage.
- IP limits can affect multiple learners sharing a school or household network. Tune thresholds using observed traffic.
- Educator review still uses a static backend bearer token. A production deployment should move reviewer accounts to authenticated role-based access control.
- Child-facing production release still requires a complete privacy, consent, retention, safeguarding and security review.

## Verification

The local automated suite passes 194 tests; two optional real-service integration tests are skipped locally and configured as CI jobs with ephemeral Redis and MySQL services. It verifies cookie signing, tamper rotation and expiry; session-isolated analytics and drafts; quiz ownership; untrusted-origin rejection; no-store/security headers; and IP-level quota enforcement including resistance to caller-supplied forwarded-IP headers. These checks do not replace a deployment security assessment.
