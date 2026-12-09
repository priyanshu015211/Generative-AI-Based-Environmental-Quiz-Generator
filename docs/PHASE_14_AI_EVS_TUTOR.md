# Phase 14 — AI Environmental Studies Tutor

## Status

Implemented as an OpenAI Responses API integration. Live responses require the backend `OPENAI_API_KEY`. When unavailable, the app disables the composer and the API returns `503`.

## Behaviour

- The request must reference an exact active EVS profile and topic.
- The backend resolves the learner stage and stage-specific language guidance.
- The prompt includes only the selected EVS topic, mapped concepts, curriculum scope note and source reference metadata.
- The tutor is instructed to stay within environmental learning, use age-appropriate examples, avoid distressing detail for younger learners, avoid exposing private data, and state when the supplied context does not answer a question.
- Short in-memory conversation history is passed to the Responses API; no OpenAI-side conversation identifier is stored by this application.

## Source limitation

The tutor does not currently retrieve the full text of linked books, source documents or syllabus PDFs. It receives the source title and URL as references, along with catalogue topic metadata. It is not a textbook-grounded RAG system and may still make factual mistakes. Learners should be encouraged to check important facts against teacher-approved material.

## Limits and retention

- User message length: maximum 1,200 characters.
- Maximum 20 user turns per tutor session.
- Maximum 1,000 in-memory sessions per API process; oldest session is removed when the cap is reached.
- Maximum 50 tutor messages per browser learner identifier per day.
- Tutor sessions disappear on API restart and are not stored in student accounts.
- Browser learner identifiers are not authentication. Per-learner quotas can be bypassed and are not production abuse prevention.

## Child privacy notice

The UI tells learners not to enter names, addresses, phone numbers, school identifiers or other personal information. No authentication, parental consent workflow or production child-safety moderation service is implemented yet. Do not expose the prototype publicly to children until those controls are designed and reviewed.

## Configuration

```dotenv
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
```

The key belongs only in the backend `.env` file. Never expose it to React.

## API reference

- OpenAI Responses API: https://platform.openai.com/docs/api-reference/responses
