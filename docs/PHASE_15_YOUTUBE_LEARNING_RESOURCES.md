# Phase 15 — Gemini-assisted EVS YouTube Search

## Status

Implemented as Gemini-assisted search-phrase generation with direct YouTube search links. The application does not call the YouTube Data API and does not require a YouTube API key or a separate YouTube Cloud project.

## Search behaviour

- The backend resolves the exact EVS topic from the learner's selected school or college profile.
- When `GEMINI_API_KEY` is configured, the backend asks Gemini for one short, age-aware search phrase. The learner stage and safe profile context are included; no student name, email, school identifier or other direct personal information is sent.
- `GEMINI_MODEL` selects the model and defaults to `gemini-3.8-flash`.
- The phrase is sanitized and converted to a normal `https://www.youtube.com/results?search_query=...` URL.
- If Gemini is not configured, is unavailable, returns an invalid response or reaches a quota limit, the service creates a deterministic age-aware search phrase instead.
- The Learning Videos page displays the phrase and opens YouTube in a new tab.
- EcoQuiz does not retrieve video titles, channels, thumbnails, video IDs or descriptions. It does not claim that a particular result is verified, safe or endorsed.

## Configuration

```dotenv
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.8-flash
```

No `YOUTUBE_API_KEY` is required. Keep `GEMINI_API_KEY` on the backend only. Never expose it through a `VITE_*` variable. The same backend-only Gemini key and configured Gemini model are shared by AI question generation, the EVS tutor and YouTube search-phrase generation.

## Rate limits

The application limits video-search phrase generation to eight requests per signed browser session, 20 per client IP and 80 globally per UTC day. With `REDIS_URL`, Phase 18 enforces these counters atomically in a shared Redis store; development without Redis uses an in-memory fallback. A real Redis concurrency/failover test is still required before production traffic.

## Child-safety limitations

YouTube search results are external and may include inaccurate, promotional or unsuitable material. This feature does not run SafeSearch, inspect videos, moderate transcripts or maintain a curated channel allow-list. A parent or educator must review results before recommending them to a child.

## Gemini API reference

- Gemini API `generateContent`: https://ai.google.dev/api/generate-content
- Gemini API models: https://ai.google.dev/gemini-api/docs/models
- Gemini API pricing: https://ai.google.dev/gemini-api/docs/pricing


See [Gemini provider migration](docs/GEMINI_PROVIDER_MIGRATION.md) for the unified AI provider configuration.
