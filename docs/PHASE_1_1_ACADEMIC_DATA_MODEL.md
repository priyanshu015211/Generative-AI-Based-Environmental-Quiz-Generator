# EcoQuiz AI — Phase 1.1 Academic Data Model

## 1. Confirmed initial scope

### School
- Karnataka curriculum pathway, Classes 1–12.
- Model the curriculum authority and curriculum version explicitly.
- Keep the school stage and PUC stage representable as distinct academic pathways where the source curriculum requires it.
- Do not assume every class has the same subject list, language, textbook, or assessment structure.

### College
- Undergraduate engineering: BE and BTech.
- Support university-affiliated and autonomous institutions.
- Support branches, scheme versions, academic years, semesters, subjects, units/modules, and concepts.
- Do not hardcode a single university, branch, or scheme as the only supported option.

### Shared learning services
Both pathways share question delivery, quiz attempts, chatbot, video resources, learning outcomes, and concept-level performance. The content and curriculum filters remain pathway-specific.

## 2. Design principles

1. Curriculum-first: a student is filtered against a versioned curriculum, not just a board label.
2. No invented syllabus: subjects, chapters, units, concepts, and outcomes must be imported from verified sources.
3. Flexible levels: class and semester are records, not hardcoded application branches.
4. Explicit provenance: every imported curriculum record should retain its source URL/title and verification state.
5. Reusable content: questions can map to multiple concepts and curriculum locations only after review.
6. Stable identifiers: use primary keys internally; use stable codes/slugs for import/export.
7. Separate learning content from UI: Streamlit pages should call services/repositories rather than query tables directly.
8. Keep historical attempts reproducible: preserve the curriculum/question versions used when a test was taken.

## 3. Academic hierarchy

### School / PUC
Academic authority → curriculum version → academic program → class/stage → subject → chapter → concept → learning outcome.

### Undergraduate engineering
University/autonomous institution → degree program (BE/BTech) → branch → scheme/curriculum version → semester → subject → unit/module → concept → learning outcome.

A common `academic_levels` table represents class, PUC year, or semester, but the program and level type determine what a level means.

## 4. Core tables and relationships

| Table | Responsibility |
|---|---|
| `academic_boards` | Board/curriculum authority identities |
| `institutions` | Universities and autonomous colleges |
| `academic_programs` | School, PUC, BE, BTech and named engineering programs |
| `curriculum_versions` | Versioned syllabus/scheme and its source |
| `program_curricula` | Connects a program to the curriculum version it uses |
| `academic_levels` | Class, PUC year, or semester |
| `curriculum_subjects` | Subject offered at a particular level and curriculum |
| `chapters_units` | School chapters or college units/modules |
| `concepts` | Atomic concepts under a chapter/unit |
| `learning_outcomes` | Observable learning outcomes for concepts |

Assessment, users, videos, chat and analytics are designed as the next schema layer after the academic hierarchy is reviewed.

## 5. Important modeling decisions

### Board and PUC handling
Do not encode "Karnataka State Board" as the only identifier for every class from 1 to 12. The `academic_boards` table can represent the relevant authority/curriculum source, while `academic_programs` and `academic_levels` represent school classes and PUC years. This avoids falsely assuming the same authority and syllabus structure applies to all stages.

### Engineering scheme handling
A BE/BTech degree is not enough to identify a syllabus. The curriculum version must retain institution/university, branch, scheme name/code, and academic year/effective period. The official VTU scheme-and-syllabus catalogue demonstrates why this is necessary: it publishes multiple programs, branches, and scheme/semester resources.

### Student profile
A student's selected curriculum should point to a specific `program_curricula` record and `academic_level`. A student should not be able to select a subject from a different board, scheme, branch, or semester accidentally.

### Questions and concept analytics
Questions should be mapped to one or more concepts. Concept-level performance should be computed from scored answers, not guessed from the overall quiz percentage. Each attempt should retain the question and curriculum version identifiers used at the time.

### Curriculum source quality
Each curriculum version and imported content item should record a source URL, source title, retrieval date, review status, and reviewer where possible. A draft import must not be presented to students as verified syllabus content.

## 6. Implementation sequence

### Step 1 — Confirm curriculum identifiers
- Define Karnataka school and PUC authority records based on official curriculum sources.
- Define engineering institution types: university-affiliated and autonomous.
- Decide first engineering university/scheme to import; do not assume VTU is the only one.
- Decide initial languages.

### Step 2 — Create academic identity tables
- Create boards, institutions, programs, curriculum versions, program-curriculum mappings.
- Add constraints to prevent duplicate curriculum codes/versions.
- Add sample metadata only; do not invent syllabus content.

### Step 3 — Create academic level and subject tables
- Add school class levels 1–12.
- Add PUC levels where the selected curriculum uses them.
- Add engineering semester levels for each supported program/scheme.
- Import subjects only from verified syllabus sources.

### Step 4 — Create chapter/unit/concept hierarchy
- Import chapter or module titles.
- Add concepts and learning outcomes.
- Preserve source page/section references when available.
- Review imported structure before publication.

### Step 5 — Add student academic profile
- Store pathway, curriculum selection, program and current level.
- Validate that selected subject belongs to the student's curriculum and level.
- Allow a profile to change curriculum over time without rewriting old attempts.

### Step 6 — Add assessment content mappings
- Add questions and options.
- Map each question to concepts and curriculum locations.
- Add validation and review status.
- Keep generated questions in draft until answer and curriculum alignment are checked.

### Step 7 — Add analytics and learning resources
- Store individual student answers.
- Aggregate performance by concept.
- Map videos to concepts and retain YouTube video IDs/metadata.
- Use weak concepts to recommend videos, chatbot explanations, and retests.

### Step 8 — Integrate and test
- Add repository/service layer.
- Add tests for board/program/level filtering.
- Test invalid combinations (e.g. Class 8 student selecting an engineering semester subject).
- Test curriculum version changes and historical attempts.
- Run existing quiz tests after every migration.

## 7. Acceptance criteria for Phase 1.1

- The schema can represent Karnataka school classes 1–12 without hardcoding class names in application logic.
- PUC years can be represented with their own curriculum authority/version.
- BE and BTech programs can be represented across multiple institutions and branches.
- Engineering scheme and academic year are explicit.
- Subjects are linked to a curriculum and academic level.
- Chapters/units contain concepts and learning outcomes.
- The schema does not contain fabricated subject/chapter lists.
- Existing JSON quiz functionality remains operational while migration is incremental.

## 8. Out of scope for this phase

- Full syllabus ingestion for every class and engineering branch.
- Student authentication implementation.
- LLM provider integration.
- YouTube API calls.
- Final mastery algorithm.
- Production deployment.

These are later implementation phases after the academic model is reviewed.
