# Phase 6 — Quiz Analytics and Student Performance

## Objective

Use completed quiz results and the existing curriculum-to-question mappings to show student progress at overall, course, module, and concept level. This phase intentionally remains database-free.

## Implemented behaviour

- Every submitted quiz creates one analytics attempt record in FastAPI process memory.
- The frontend creates and stores an anonymous browser-local learner identifier and sends it when creating a quiz.
- Analytics queries are filtered by that identifier so ordinary browser profiles do not share one report by default.
- The attempt record stores question identifiers, curriculum metadata, and correctness only. Selected answers, correct-answer text, and explanations are not copied into the analytics record.
- Overall metrics combine both question banks.
- Course, module, and concept metrics include only curriculum-mapped attempts. Environmental questions remain unmapped and are not assigned to VTU AIML concepts.
- Course and module accuracy is weighted by the number of question responses, not by averaging quiz percentages.
- Up to ten recent attempts are returned.

## Concept classification and recommendations

A concept needs at least two question responses before it can be classified. This avoids treating one missed item as a reliable weakness.

| Status | Rule | Meaning |
|---|---|---|
| More practice needed | Fewer than 2 responses | Insufficient evidence |
| Needs review | At least 2 responses and below 60% accuracy | Review the module and practise again |
| Developing | At least 2 responses and 60% to below 80% accuracy | Review missed answers and repeat practice |
| Strong | At least 2 responses and 80% or higher accuracy | Maintain the skill with later practice |

A concept with one or more misses but fewer than two responses appears as a provisional signal, not a confirmed weak concept. The threshold is a simple product rule for this early stage, not a validated educational assessment standard.

## API

`GET /api/analytics/summary?learner_id=<browser-id>` returns:

- overall metrics for all quiz modes;
- separate general/environmental metrics;
- curriculum metrics;
- course summaries with nested module and concept summaries;
- confirmed weak concepts and provisional review signals;
- the ten latest completed attempts;
- a note describing in-memory retention limitations.

Quiz creation endpoints accept an optional `learner_id`. Existing API clients remain compatible through the `anonymous` default.

## Frontend

- New Performance navigation item and page.
- Overall KPI cards, course accuracy bars, module summaries, concept status labels, weak-topic suggestions, and recent quiz attempts.
- Quiz completion screens link directly to the performance report.
- Empty state guides students to the question bank or environmental quiz.

## Storage and privacy limitations

- The learner identifier is anonymous browser-local grouping, not authentication or an account credential.
- Attempts and reports live in process memory and are cleared when the FastAPI process restarts.
- There is no cross-device sync, account login, or durable progress history.
- SQL/MySQL files remain disconnected and are not executed.

## Validation

- Existing tests retained.
- New unit tests cover safe analytics records, empty summaries, and minimum concept sample size.
- New API tests cover course/module/concept aggregation, general-vs-curriculum separation, browser-ID isolation, and learner-ID validation.
