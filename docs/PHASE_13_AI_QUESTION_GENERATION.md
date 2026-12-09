# Phase 13 — AI EVS Question Generation

## Status

Implemented as a configurable backend integration. A live model call requires `OPENAI_API_KEY` and a model enabled for the API account. Without a key, the frontend displays a configuration warning and the API returns `503` rather than fabricating generated content.

## Flow

1. The learner selects an active academic profile and an imported EVS topic.
2. FastAPI resolves the exact school or college EVS catalogue context.
3. The backend derives the learner-stage policy and checks that the requested difficulty is allowed.
4. The backend sends topic, description, concept names, curriculum scope notes and source reference metadata to the OpenAI Responses API.
5. Structured JSON output is parsed and validated for count, question format, difficulty, answer-option consistency, explanation length, cognitive level and selected-topic concept membership.
6. Valid output is stored in `data/ai_generated/question_drafts.json` with `AI_DRAFT_REVIEW_REQUIRED` status.
7. Generated content is never inserted into an active question bank automatically.

## Important grounding limitation

The current implementation is **topic/context-scoped**, not a complete retrieval-augmented generation (RAG) pipeline. It supplies the selected topic and curriculum metadata plus source titles/URLs. It does not fetch, parse or embed full textbooks, syllabus PDFs or textbook pages from those URLs. A source link in the prompt does not mean the model has read the linked document.

The generator prompt explicitly prohibits unsupported syllabus claims, fabricated sources and official-exam wording. These prompt constraints and structural validators reduce risk but do not prove factual correctness.

## Draft review controls

- Student-facing page lists only the current browser learner identifier's draft sets and supports downloading JSON for educator review.
- The educator review queue is available at `GET /api/ai/question-drafts/review-queue`.
- Educator decisions are written through `POST /api/ai/question-drafts/{draft_id}/{question_id}/review`.
- Both educator routes require the `X-Educator-Token` header, matched against backend-only `EDUCATOR_REVIEW_TOKEN` using constant-time comparison.
- Approved questions are marked `APPROVED_FOR_MANUAL_EXPORT`; approval does not modify the live question bank. A controlled manual export/import is still required.
- The token endpoint is a development-stage review gate, not a full teacher identity, role, audit or access-management system.

## Configuration

```dotenv
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
EDUCATOR_REVIEW_TOKEN=
ECOQUIZ_DRAFTS_PATH=data/ai_generated/question_drafts.json
```

API keys and review tokens must remain on the backend. Do not put them in `VITE_*` variables or frontend source files.

## Prototype limits

- Maximum 3–5 questions per generation request (schema permits 3, 4 or 5).
- Up to 10 generation requests per browser learner identifier per day, held in API memory.
- Browser learner identifiers are not authenticated identities and can be spoofed; usage limits are not abuse or billing controls.
- The draft JSON store is local to one backend filesystem. Multi-worker deployments need shared durable storage and locking.
- Educator must verify factual accuracy, age appropriateness, curriculum alignment, answer key and explanation before publication.

## API references

- OpenAI Responses API: https://platform.openai.com/docs/api-reference/responses
- OpenAI Structured Outputs: https://platform.openai.com/docs/guides/structured-outputs
