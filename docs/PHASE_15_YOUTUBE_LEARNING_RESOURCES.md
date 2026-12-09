# Phase 15 — YouTube EVS Learning Resources

## Status

Implemented as a backend YouTube Data API v3 search integration with a frontend learning-video page. Real search results require `YOUTUBE_API_KEY`. When no key is configured, the service returns an explicit unconfigured state and a normal YouTube search URL; it does not claim that API recommendations were retrieved.

## Search behaviour

- Search topic is built from the selected EVS topic name and up to three mapped concept names.
- Search query also includes a learner-stage phrase (primary, upper primary, middle school, secondary, senior secondary or college).
- The backend calls `search.list` with `type=video`, `part=snippet`, `safeSearch=strict`, `regionCode=IN`, `relevanceLanguage=en`, `videoEmbeddable=true` and a maximum of six results.
- Returned cards include video ID, title, description, channel, published date, thumbnail and YouTube watch/embed URLs.
- Search responses are cached in API memory for six hours.
- The app opens videos on YouTube; it does not autoplay videos.

## Content safety limitation

YouTube's `safeSearch=strict` is a discovery filter intended to exclude restricted results; it is not a child-safety certification or a guarantee that a video is educational, accurate, non-commercial or age-appropriate. The interface explicitly tells users that a teacher/parent should review results before assigning them to children. No automated channel allow-list, transcript moderation, or video-content review is implemented.

## Quota guardrails

The current local prototype limits video-search requests to eight per browser learner identifier per day and 80 search attempts per API process per day. The project-level guardrail leaves headroom below YouTube's documented default quota of 100 `search.list` calls per day. Because the browser identifier is not authentication and counters are process-local, this is not a secure project-wide quota manager. Production deployment needs shared quota accounting and monitoring in Google Cloud Console.

The quota calculator currently states that each `search.list` call costs one quota unit and that projects default to 100 such calls per day (subject to project settings and future changes).

## Configuration

```dotenv
YOUTUBE_API_KEY=
```

Keep the API key on the backend. Do not expose it through `VITE_*` variables.

## API references

- YouTube `search.list`: https://developers.google.com/youtube/data/reference/rest/v3/search
- YouTube quota calculator: https://developers.google.com/youtube/data/determine_quota_cost
