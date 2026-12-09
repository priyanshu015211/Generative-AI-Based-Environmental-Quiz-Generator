# Phase 7 — Unified School and College Pathways

## Goal

Keep school education and college education as separate academic tracks inside one EcoQuiz AI application. The college track preserves the existing VTU B.E. AIML 2025 catalogue. The new school track supports board/class profile selection for CBSE, CISCE (ICSE/ISC), and Karnataka State Board.

## Implemented

### School profile options

A JSON board catalogue at `data/curricula/schools/board_catalog.json` describes supported boards, authorities, class-level identifiers, pathway labels, source references, and current content status.

- **CBSE:** Classes 1–12. Grade stages are labelled Primary (1–5), Middle (6–8), Secondary (9–10), and Senior Secondary (11–12) for application navigation only.
- **CISCE:** Classes 1–8 use the general CISCE school-curriculum path, Classes 9–10 use the ICSE path, and Classes 11–12 use the ISC path.
- **Karnataka State Board:** Classes 1–10 use the state-curriculum path; PUC I and PUC II are separate options, not relabelled as ordinary Classes 11 and 12.

For Classes 11–12 / PUC I–II, an optional broad stream label can be recorded. It is not a subject combination and does not imply a fixed offering by the school or college.

### Backend

- `GET /api/education/options` returns both school and college pathway options.
- `POST /api/profile/school` validates and creates a school profile.
- Existing `POST /api/profile` remains unchanged for the VTU college path.
- School subject coverage is explicitly returned as `NOT_IMPORTED` until verified subject/catalogue data is added.

### Frontend

- The My Curriculum page now lets learners choose School or College education.
- School learners can select board, class / PUC year, academic session, medium of instruction, optional stream, name, and school name.
- School profiles are stored in browser `localStorage`, consistent with the no-database milestone.
- The school profile preview lists its source pages and clearly states that subjects and chapters are not yet imported.
- The VTU question bank is withheld from school profiles to avoid presenting engineering questions as school content.
- The environmental practice bank remains available but is labelled as general practice, not board/class-aligned content.
- Browser analytics identifiers are scoped by profile curriculum/program to reduce accidental mixing between separate learning profiles on one browser.

## Content provenance and scope

The board catalogue is a profile-selection structure, not a syllabus import. Official source references are recorded with each board entry:

- CBSE official 2026–27 curriculum page: `https://cbseacademic.nic.in/curriculum_2027.html`.
- CISCE affiliation guidelines describe the Council's curriculum through Class VIII and ICSE / ISC examination syllabuses for Classes IX–X and XI–XII. Official 2027 syllabus pages are referenced separately.
- DIKSHA Karnataka describes DSERT as the academic authority for schools adopting the Karnataka state curriculum. A secondary IndiaCode reproduction of the Karnataka Pre-University rules identifies first-year and second-year PUC and defines higher-secondary education as Classes XI and XII; the department's own Gazette/document should be checked before importing subjects.

No school subject lists, chapter lists, learning outcomes, or board-specific questions were invented or seeded in this phase. A separate curriculum-import phase must check the correct official document and academic/examination year for each class, subject, medium, and board. Subject combinations for senior secondary / PUC must be represented as configurable offerings rather than hardcoded solely from a broad stream name.

## Storage and privacy boundary

- No SQL, MySQL, or database integration was added.
- School profiles are stored locally in the browser.
- The profile asks only for optional name and institution, board, class, session, medium, and optional stream. It does not ask for date of birth, personal email, phone number, or exact home address.
- Browser-local identifiers are pseudonymous and are not authentication. The existing analytics store remains in FastAPI process memory and is cleared when the API restarts.

## Tests

The school profile service tests cover board coverage, CISCE class-stage mapping, Karnataka PUC handling, invalid board/grade combinations, stream validation, session format, and explicit `NOT_IMPORTED` status. API integration tests cover options discovery and school-profile creation while retaining the college profile endpoints.

## Next development stage

Import and verify a small school pilot curriculum first (recommended: CBSE Class 6), including subjects, chapters, concepts, source page references, and learning outcomes. Then add the equivalent CISCE and Karnataka state paths. Do not generate board-aligned questions until their mappings point to verified class/subject/chapter/concept records.
