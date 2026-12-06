# Phase 2 — Student Academic Profile

## Objective

Introduce a student academic profile that identifies the curriculum and academic level to use in later learning modules. This phase deliberately uses the existing JSON curriculum catalogue and Streamlit session state; it does not introduce MySQL, user accounts, or server-side profile persistence.

## Current supported catalogue

The current profile screen exposes only the curriculum data actually present in the repository:

- Authority: Visvesvaraya Technological University (VTU), Belagavi
- Programme: B.E. in Artificial Intelligence and Machine Learning
- Scheme: VTU UG Engineering 2025 Scheme
- Academic year: 2025–26
- Semester coverage: III–VIII
- Semesters III–VI: COMMON pathway
- Semesters VII–VIII: Scheme A or Scheme B must be selected

School boards, other universities, other branches, semesters I–II, and other scheme versions are not shown as selectable until corresponding curriculum catalogues are added and reviewed.

## Implementation

- `src/student_profile/profile_service.py` loads the catalogue from JSON, returns available semesters and pathways, validates user selections, and creates a normalized profile object.
- `pages/1_Student_Academic_Profile.py` provides the Streamlit profile screen and a course-level preview for the selected semester/pathway.
- `app.py` links to the profile page without altering the existing quiz flow.
- `tests/test_student_profile.py` covers available semesters, pathway rules, profile creation, invalid inputs, and course previews.

## Session and data handling

- The profile is held in `st.session_state["student_profile"]` for the active Streamlit session.
- It is not written to MySQL, a local shared JSON file, or another server-side store.
- The page provides a JSON download so a student can keep a local copy.
- Clearing the profile removes it from the active session.

## Scope limitations

- The catalogue contains course/scheme metadata, not detailed units, topics, or learning outcomes.
- Elective selection is not part of this profile phase; selection slots are shown as slots in the course preview.
- Saving a profile does not yet personalize the existing environmental quiz questions. That integration belongs to a later curriculum/question-bank phase.
- No authentication or cross-session persistence is provided.

## Verification

Run from the repository root:

```powershell
pytest -q
python -m src.curriculum.catalog_validator data/curricula/college/vtu/be_aiml_2025.json
```

The UI itself should also be checked locally with:

```powershell
streamlit run app.py
```
