# Phase 1.2 — VTU B.E. AIML 2025 Scheme Catalogue

## Purpose

This phase adds a source-grounded **course/scheme catalogue** for one pilot engineering programme. It does not yet import chapter, unit, topic, concept, or learning-outcome content, and it does not change the existing Streamlit quiz workflow.

## Selected programme

- Authority: Visvesvaraya Technological University (VTU), Belagavi
- Programme: **B.E. in Artificial Intelligence and Machine Learning**
- Scheme: 2025 scheme, effective from academic year 2025–26
- Pilot coverage: semesters III–VIII
- Final-year pathways: Scheme A and Scheme B are represented separately

The VTU catalogue distinguishes **Artificial Intelligence and Machine Learning** from **CSE (Artificial Intelligence & Machine Learning)**. These programme identities must not be merged. This seed is for the former only.

## Official sources

1. VTU, *Scheme of Teaching and Examinations 2025 — B.E. in Artificial Intelligence and Machine Learning*, V4: <https://vtu.ac.in/pdf/2025syll3to8/34aimlsch.pdf>
2. VTU UG Engineering Scheme and Syllabus catalogue: <https://vtu.ac.in/en/b-e-scheme-syllabus/>
3. VTU Circular 3076, dated 9 September 2026, concerning the updated III-semester scheme/syllabus under the 2025 scheme: <https://vtu.ac.in/pdf/2025syll3to8/3076.pdf>

The circular is recorded as an update note for **semester III**. It is not treated as a blanket update to every semester in the scheme PDF.

## Seed file

`data/curricula/college/vtu/be_aiml_2025.json`

The seed contains:

- programme, scheme, academic-year, and source-provenance metadata;
- semester records for III, IV, V, VI, VII, and VIII;
- course codes, course categories, titles, credits, and assessment metadata where the scheme table provides them;
- separate Scheme A and Scheme B course rows for semesters VII and VIII;
- selection-slot metadata and the selectable options explicitly listed in the source;
- source PDF page references for the transcribed scheme rows.

The JSON includes a stable local `slot_identifier` for every row. Where the source row does not provide an individual course code, the local identifier is not presented as a VTU course code.

## Scope boundaries and limitations

- Semesters I and II are not included in this import.
- The file is a scheme-level catalogue, not a full subject syllabus.
- Detailed units, topics, concepts, learning outcomes, and question mappings are not seeded yet.
- Some Scheme B elective slots refer to online VTU/NPTEL courses without enumerating specific course titles in this scheme document. Their options arrays are intentionally empty; the programme must not fabricate options.
- Environmental Science Project (`1BEP408`) is recorded as a project course in semester IV. No chapters or topics are inferred from its title.
- Lateral-entry and non-credit entries are retained as shown in the scheme, with their applicability described in notes where needed.
- This is a single programme seed. Other universities, autonomous institutions, branches, and scheme years must be stored as separate programme/curriculum records.

## Validation

`src/curriculum/catalog_validator.py` validates JSON structure, declared semesters/pathways, unique course identifiers, selection-slot relationships, and elective option structure. It does not independently authenticate a source document or prove academic correctness. Source review remains necessary.

Run the full test suite:

```powershell
pytest -q
```

Validate this catalogue directly:

```powershell
python -m src.curriculum.catalog_validator data/curricula/college/vtu/be_aiml_2025.json
```

The MySQL migration is:

`src/database/migrations/001_extend_curriculum_subjects_for_course_catalog.sql`

It extends the Phase 1.1 schema with pathway/selection/assessment fields and a normalized child table for selectable course options. It has **not** been executed against a live MySQL database. Apply Phase 1.1 schema first, then review and execute the migration in a development database.
