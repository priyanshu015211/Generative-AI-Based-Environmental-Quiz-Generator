# Child Privacy and Production Release Gates

This document records safeguards and work that must be completed before EcoQuiz AI processes real schoolchildren's personal data or is offered as a public child-facing service.

## Current implementation boundaries

- Child learner profiles are parent-managed; children do not have their own login accounts.
- Development profile creation requires an explicit parent acknowledgement but records `DEV_ATTESTED_NOT_VERIFIED`.
- That development acknowledgement is not a verified identity check, not a verifiable parental-consent mechanism, and not a legal compliance claim.
- Child-profile creation is blocked when `APP_ENV=production` until a verifiable parental-consent provider is integrated.
- Account login in production remains disabled for accounts without email verification. No email verification delivery/provider is integrated in this version.
- Educator accounts are self-registered; institutional identity/employment verification is not implemented. Parent sharing is opt-in and revocable.
- The development workflow must use synthetic test profiles only. Do not enter real child names, contact details, school IDs, dates of birth or other personal information.

## Required gates before production use with children

1. **Legal and privacy review:** Obtain qualified review of the Digital Personal Data Protection Act, 2023, applicable rules, commencement notifications and any sector/education requirements. Map data purposes, roles, notices, consent and retention to the actual deployment.
2. **Verifiable parental consent:** Integrate and test an appropriate provider/process that verifies the adult and obtains valid, auditable parental consent before processing child personal data. A checkbox, self-declared parent role, email address, or development attestation is not sufficient by itself.
3. **Parent account verification:** Integrate verified email delivery and account recovery. Assess additional adult/guardian verification needed for the selected consent provider and use case.
4. **Educator verification:** Verify school/institution affiliation and educator authority before allowing educator accounts to receive child data. Keep parent-granted, class-specific access and revocation.
5. **Data minimisation:** Avoid full legal names, DOB, addresses, phone numbers, location, photos and school identifiers unless strictly required and approved. Do not send child identity fields to AI providers or third-party search services.
6. **AI provider review:** Review provider terms, retention, training use, region, sub-processors and age-related requirements. Send only topic and learning-stage context; never send identifiable child data. Add prompt-injection, harmful-output and factuality review appropriate to school learners.
7. **Teacher/parent review of learning content:** AI-generated questions and video search phrases are not automatically trusted. Maintain review status, provenance and a process to report/remove unsuitable content.
8. **Authentication hardening:** Add email verification, password reset, MFA for privileged educators, session rotation, logout-all-sessions and abuse monitoring. Consider CSRF tokens for any deployment requiring cross-site cookies.
9. **Shared rate limits:** Phase 18 adds an atomic Redis-backed shared limiter for AI and YouTube daily budgets, required at production startup and fail-closed on outage. Complete real Redis concurrency, multi-worker and failover tests. Other active quiz/tutor state is still process-local, so the current reference deployment is one worker and must not be horizontally scaled until that state is shared/persistent.
10. **Database operations:** Use MySQL over a private network with TLS, least-privilege credentials, managed backups, restore drills, patching, migration versioning, monitoring and secret rotation.
11. **Retention and erasure:** Document retention periods and implement erasure across primary database, replicas, logs, backups and provider systems, subject to applicable lawful retention requirements.
12. **Operational security:** Enforce HTTPS, trusted-host/proxy settings, strict CORS and CSRF policy, request-size limits, structured redacted logs, dependency scanning, vulnerability handling and incident response.
13. **Child safety:** Define reporting/escalation, moderation, content filtering, age-appropriate explanations and adult supervision expectations. Do not create public messaging or social features without a separate safety review.
14. **Production testing:** Run integration tests against an actual MySQL staging service, browser tests against the production build, accessibility checks, mobile tests, load tests, backup-restore tests and an independent security review.

## Regulatory source notes

India's DPDP Act and the Digital Personal Data Protection Rules, 2025 establish a framework relevant to processing children's personal data, including verifiable parental-consent provisions. Commencement is phased, so do not describe the entire framework as already operative. The Gazette notification G.S.R. 846(E), dated 13 November 2025, states that Rules 1, 2 and 17–21 commence on publication; Rule 4 commences one year later; and Rules 3, 5–16, 22 and 23 commence eighteen months after publication. Rule 10 (verifiable parental consent) is within Rules 5–16; on the printed Gazette date, its scheduled commencement is 13 May 2027, subject to any later official amendment or notification. The Act also has a separate phased commencement notification. Check the latest Gazette notifications and obtain qualified legal advice for the actual launch date and data flows.

Official references:

- [MeitY / Press Information Bureau — DPDP Rules, 2025](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2190655&lang=1&reg=3)
- [Gazette of India — Digital Personal Data Protection Rules, 2025](https://egazette.gov.in/WriteReadData/2025/267650.pdf)

This technical document is not legal advice or a certification of compliance. Obtain qualified legal advice for the specific service, operating entity, data flows and launch date.
