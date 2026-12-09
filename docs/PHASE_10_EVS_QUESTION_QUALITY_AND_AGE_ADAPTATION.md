# Phase 10 — EVS Question Quality and Age Adaptation

## Implemented

- Added learner-stage derivation for school grades 1–12 and college learners.
- Added stage-specific difficulty policies:
  - Classes 1–2: Easy.
  - Classes 3–5: Easy / Medium.
  - Classes 6–8: Easy / Medium.
  - Classes 9–10: Medium / Hard.
  - Classes 11–12: Medium / Hard.
  - College: Easy / Medium / Hard.
- Quiz selection now filters to the learner stage and rejects a difficulty request outside that stage's policy.
- Added deterministic question-bank quality checks for IDs, duplicate text, question types, answer/options consistency, explanations, learner-stage metadata and source/topic/concept mappings.
- Added question-level cognitive labels such as recall, understanding, application and analysis to the imported school and BCS508 practice drafts.
- The quiz selector enforces the learner-stage difficulty policy at API level; a request for a disallowed difficulty is rejected rather than silently served.

## Current bank coverage

- School: 108 draft practice questions across CBSE Class 6, CBSE Classes 9–10 and CISCE Classes 9–10.
- College general practice: 105 questions, retained as non-university-specific EVS practice.
- VTU BCS508-specific additions: 12 original questions written against the five BCS508 modules.

## Review limitations

Automated checks are structural. They do not prove scientific accuracy, completeness, age suitability, or agreement with an educator's interpretation of source material. School questions remain `DRAFT_REVIEW_REQUIRED`; existing general college questions remain `REVIEW_RECOMMENDED`; BCS508-specific questions remain `DRAFT_REVIEW_REQUIRED`. No question is represented as an official board or VTU exam question.

The stage policy is broader than current content coverage. A profile may be created for any supported grade, but a usable EVS bank is exposed only for the exact imported board, class, academic session and medium.
