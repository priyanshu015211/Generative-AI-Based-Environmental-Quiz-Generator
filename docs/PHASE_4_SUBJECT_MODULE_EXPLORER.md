# Phase 4 — Subject and Module Explorer

## Goal

Allow a student with a saved academic profile to browse the subjects in the selected semester, inspect the detailed syllabus modules currently supported by verified source records, and see an explicit status when detailed syllabus data is unavailable or withheld.

## Implemented

- Added a JSON syllabus catalogue at `data/syllabi/college/vtu/be_aiml_2025_semester_4.json`.
- Added a reusable syllabus lookup and annotation service at `src/curriculum/syllabus_service.py`.
- Extended the FastAPI curriculum response with detailed-syllabus coverage metadata.
- Annotated semester course lists with `AVAILABLE`, `PENDING_REVIEW`, `NOT_IMPORTED`, or `NOT_APPLICABLE` status.
- Added a course syllabus endpoint that validates semester, pathway, course membership, verification state, and catalogue metadata before returning module details.
- Added React subject search, course-category filtering, syllabus status cards, module accordions, source links, and responsive styling.
- Kept curriculum and syllabus source data in JSON. No database connection or SQL migration is used.

## Source documents reviewed

- [VTU B.E. scheme and syllabus catalogue](https://vtu.ac.in/en/b-e-scheme-syllabus/) — catalogue entry for the 2025 UG Engineering scheme.
- [VTU B.E. AIML 2025 Scheme, Semester IV detailed syllabus (PDF)](https://vtu.ac.in/pdf/2025syll3to8/4aimlsyll.pdf) — source for the four detailed course records imported below.
- [VTU-linked Semester III syllabus PDF](https://vtu.ac.in/pdf/2025syll3to8/34cscommsyll.pdf) — reviewed copy carries a visible `Draft Syllabus` watermark, so detailed module records were not imported as verified data.

## Verified detailed syllabus coverage

The current imported detailed syllabus data is limited to these four Semester IV courses:

| Course code | Course title |
|---|---|
| `1BAI402` | Design and Analysis of Algorithms |
| `1BAI403` | Database Management Systems |
| `1BAI404` | Machine Learning |
| `1BCS407` | Biology for Computer Engineers |

Each record contains five module summaries, module hours, and a reference to the corresponding page in the source PDF.

## Deliberately withheld records

`1BAI401` and `1BAIL405` appear in the scheme catalogue under Semester IV, but their detailed syllabus pages label them as Semester III. They are retained as catalogue courses but their module content is not exposed as verified until the discrepancy is resolved.

The Semester III PDF linked by VTU contains a visible draft watermark in the reviewed copy. No Semester III detailed-module records were imported as verified content. Semester V–VIII detailed syllabi have not yet been reviewed and imported. The detailed records contain concise topic summaries; they should not be treated as an exhaustive transcription of each syllabus PDF.

## API

- `GET /api/curriculum` — includes detailed syllabus coverage metadata.
- `GET /api/curriculum/semesters/{semester}/courses?pathway_code=COMMON` — returns semester courses with module availability annotations.
- `GET /api/curriculum/semesters/{semester}/courses/{course_code}/syllabus?pathway_code=COMMON` — returns verified module data for a course selected from the requested semester and pathway.

The syllabus endpoint returns:

- `200` when the verified syllabus record matches the selected course, semester, and pathway.
- `404` when the course is not in the selected semester/pathway or detailed module data has not been imported.
- `409` when a known source/catalogue discrepancy prevents safe display of the detailed module data.
- `422` when the requested pathway is invalid for the semester.

## Not included in this phase

- Mapping environmental quiz questions to VTU course/module/concept IDs.
- Generating questions from the detailed syllabus.
- Student performance analytics or weak-topic recommendations.
- MySQL, authentication, persistent profiles, or persistent quiz history.
- Detailed module syllabi for every semester or other university/board.

## Validation

Run backend tests from the project root:

```powershell
pytest -q
```

Run the React frontend locally from `frontend`:

```powershell
npm install
npm run dev
```

Build check:

```powershell
npm run build
```
