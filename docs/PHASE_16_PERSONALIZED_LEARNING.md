# Phase 16 — Advanced EVS Performance and Personalised Learning

## Status

Implemented as a deterministic, rule-based learning-plan service. It is not a trained machine-learning prediction system and does not claim to predict academic outcomes.

## Inputs

The service reads completed EVS quiz attempts held in FastAPI process memory. Each question result contributes its EVS topic and concept tags, correctness, and the attempt's learner-stage/difficulty metadata.

## Outputs

- Total EVS attempts and questions answered.
- Overall weighted accuracy.
- Distinct UTC calendar days with a completed quiz in the last seven days.
- Topic-level accuracy, sample size, priority and recommended difficulty.
- Concept-level recommendations where evidence indicates a topic may need review.
- Up to three priority topics with actions to review, ask the tutor, practise or find a related video.
- Recent accuracy trend for up to eight attempts.

## Priority rules

| Topic evidence | Priority | Guidance |
|---|---|---|
| Fewer than 3 answers | `BUILD_BASELINE` | Complete another short practice set |
| Accuracy below 60% | `HIGH` | Revisit explanations and practise again |
| Accuracy 60–79.9% | `MEDIUM` | Consolidate missed concepts |
| Accuracy 80% or higher | `MAINTAIN` | Maintain progress and consider a harder allowed set |

Concept labels use a minimum of two answers:

- Fewer than two responses: `MORE_DATA`.
- At least two, below 60%: `NEEDS_REVIEW`.
- At least two, 60–79.9%: `DEVELOPING`.
- At least two, 80% or higher: `STRONG`.

## Adaptive difficulty advisory

- A topic needs at least five answers before a difficulty adjustment is suggested.
- Accuracy of 85% or higher suggests one allowed difficulty step higher.
- Accuracy below 55% suggests one allowed difficulty step lower.
- Otherwise the previous difficulty is retained where it remains allowed.
- The learner-stage policy always overrides an out-of-stage suggestion. For example, the early-foundation stage remains Easy-only.

Recommendations are advisory. Learners retain control over quiz settings within their permitted stage policy.

## Storage limitation

All quiz attempts, analytics and learning-plan inputs remain in FastAPI process memory and are lost on restart. The browser learner identifier is not authenticated. Permanent progress, multi-device continuity and cross-device learner identity are deferred to the accounts and persistence phase.
