# Gemini provider migration

## Status

AI question generation, the EVS tutor and YouTube search-phrase generation now use the same backend-only Google Gemini API integration. No OpenAI API key or OpenAI account billing is required by the application.

## Configuration

```dotenv
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.8-flash
```

Create a Gemini API key in Google AI Studio: https://aistudio.google.com/api-keys

The backend sends the key in the `x-goog-api-key` request header. The key must never be placed in React code or a `VITE_*` environment variable.

## Shared implementation

- `src/ai_generation/gemini_client.py`: shared server-side Gemini client, model validation, response parsing and error mapping.
- `src/ai_generation/evs_ai_service.py`: structured JSON generation and existing local validation.
- `src/chatbot/evs_tutor_service.py`: topic-scoped tutor prompts sent through the shared client.
- `src/video_recommendation/youtube_service.py`: age-aware search phrase generation through the same shared client, with deterministic fallback.
- `GET /api/ai/status`: reports Gemini configuration for generator, tutor and videos.

## Behaviour and limitations

- Generated questions remain review-required drafts and are not automatically inserted into active banks.
- The tutor is topic/context scoped, not a complete textbook retrieval system.
- YouTube integration creates a search phrase and opens YouTube search results; it does not identify, rank or verify individual videos.
- When the Gemini key is absent, AI generation and tutor actions are disabled with a clear configuration message. YouTube search still falls back to a deterministic query.
- A configured key does not guarantee the selected model is enabled, available in a user's free tier, or within quota. Provider errors are surfaced without exposing the key.
- Do not send children's names, contact details, school identifiers or other personal information to the model. Review Google's current Gemini API data-use terms before using it with real student data.

## Local restart

After editing `.env`, stop and restart FastAPI. A Vite page refresh alone does not reload backend environment variables.
