# Phase 8 — CBSE Class 6 Curriculum Reference Import

## Scope

This phase adds the first school curriculum data import to EcoQuiz AI:

- Board: CBSE
- Class: 6 (`CLASS_6`)
- Academic session: 2026–27
- Medium: English
- Storage: versioned JSON only; SQL/MySQL remains deferred.

The catalogue is intentionally labelled `PARTIALLY_IMPORTED`. It is a source-linked NCERT Grade 6 reference set for the CBSE Class 6 pilot, not a complete school-specific CBSE scheme of studies. Schools may offer different language combinations and local implementation details.

## Imported records

- 7 subject/textbook reference records:
  - English — *Poorvi*
  - Mathematics — *Ganita Prakash*
  - Science — *Curiosity*
  - Social Science — *Exploring Society: India and Beyond*
  - Arts — *Kriti - I* (textbook reference only)
  - Physical Education and Well-being — *Khel Yatra* (textbook reference only)
  - Vocational Education — *Kaushal Bodh* (textbook reference only)
- 34 chapter/unit records with the chapter/activity titles listed by the NCERT CIET Grade 6 activity register.
- Separate language textbook references for Hindi (*Malhar*), Urdu (*Khayal*), and Sanskrit (*Deepakam*).
- One CBSE Computational Thinking and Artificial Intelligence framework record for Classes 6–8, stored separately from the subject list.

The NCERT Advisory for Schools lists the Grade 6 textbook references and curricular guidance. The CIET Grade 6 activity register provides unit/chapter labels and learning-activity titles for English, Mathematics, Science, Sanskrit, Hindi and Social Science. The current import only includes subject chapter/activity records where the register provides a sufficiently clear match.

## Curriculum interpretation and safeguards

### Language choices and R3

CBSE Circular Acad-17/2026, dated 9 April 2026, states that R3 is being implemented from Class VI in 2026–27 and instructs schools to finalise and notify their chosen R3 language(s). Therefore:

- The catalogue records that school-level R3 implementation is required for the pilot session.
- R3 selection is represented as `SCHOOL_SELECTED`.
- No language is preselected for an individual learner.
- The listed NCERT Grade 6 language textbooks are references only; they do not automatically establish the student's R1, R2 or R3 combination.

### Computational Thinking and AI

CBSE's Classes 3–8 framework is represented as a cross-curricular framework, not an additional standalone subject. For the middle stage (Classes 6–8), the framework gives 100 hours annually, specifies 40 hours for advanced Computational Thinking and 20 hours for introductory AI literacy, and describes interdisciplinary projects. The cited framework section does not separately give a project-hour allocation, so the project component is not assigned an inferred number of hours.

The catalogue includes the Class 6 algorithmic-thinking and AI learning-outcome statements from the framework.

### Partial chapter indexes

- Mathematics includes all ten chapter names and associated activity titles listed in the CIET register. One row labelled “We Distribute, Yet Things Multiply” appeared in the Chapter 6 block and was excluded from that chapter mapping because the label did not match the chapter. It is retained as a catalogue warning for later source review.
- Science includes CIET activity-register entries for Chapters 2–12. Chapter 1 was not added because it did not appear in the reviewed CIET activity register.
- Social Science includes only the chapter names with matching entries in the CIET register (Chapters 1, 2, 3, 4, 5, 8, 11 and 14). Missing numbers in the activity register are not treated as proof that textbook chapters do not exist. Two rows labelled “A Journey through States of Water” appeared in the Chapter 8 block and were excluded from Social Science mapping because the subject/topic label appeared inconsistent.
- Arts, Physical Education and Well-being, and Vocational Education have a textbook reference but no imported chapter list.

### Questions and assessments

No CBSE Class 6 question bank is included in this phase. The existing VTU and environmental question banks remain separate. School questions should be added in a later phase only after mapping them to this catalogue's board, class, subject, chapter, and concept records and completing an educator review.

## Code changes

- `data/curricula/schools/cbse/class_06_2026_27_english.json` — versioned curriculum reference catalogue.
- `src/curriculum/school_curriculum_service.py` — JSON loading, validation, exact-match lookup and coverage summary.
- `backend/app/main.py` — `GET /api/school-curriculum` and enriched `POST /api/profile/school` coverage response.
- `frontend/src/api.js` — school curriculum API method.
- `frontend/src/pages/SchoolEducation.jsx` — school curriculum subject/chapter explorer, language policy and CT/AI framework display.
- `frontend/src/styles.css` — responsive school catalogue presentation.
- `tests/test_school_curriculum_service.py` — catalogue integrity and matching tests.
- `tests/test_api.py` — school curriculum API and profile integration tests.

## API

Retrieve the exact imported catalogue:

```http
GET /api/school-curriculum?board_code=CBSE&grade_code=CLASS_6&academic_session=2026-27&medium_of_instruction=English
```

A nonmatching board, class, session or medium returns `404`; the API does not silently substitute a different catalogue.

`POST /api/profile/school` continues to accept profile setup for all supported boards and classes. It returns `PARTIALLY_IMPORTED` coverage only when the submitted profile exactly matches the CBSE Class 6, 2026–27, English-medium catalogue. Other selections remain profile-only.

## Verification

Run from the repository root:

```powershell
pytest -q
```

The API returns partial catalogue coverage and explicitly reports that the school question bank is `NOT_IMPORTED`.
