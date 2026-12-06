"""Streamlit page for creating a session-only student academic profile."""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from src.student_profile import (
    build_student_profile,
    get_available_semesters,
    get_courses_for_profile,
    get_pathway_options_for_semester,
    load_curriculum_catalog,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = (
    PROJECT_ROOT
    / "data"
    / "curricula"
    / "college"
    / "vtu"
    / "be_aiml_2025.json"
)

st.set_page_config(
    page_title="Student Academic Profile | EcoQuiz AI",
    page_icon="🌿",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp { background: #f5f8f4; }
    [data-testid="stMainBlockContainer"] { max-width: 1050px; padding-top: 1.7rem; }
    .profile-hero {
      padding: 1.7rem 2rem; border-radius: 20px; color: white;
      background: linear-gradient(115deg, #103b2d, #2b7552);
      margin: .5rem 0 1.2rem;
    }
    .profile-hero h1 { color: white; margin: 0 0 .45rem; font-size: 2rem; }
    .profile-hero p { color: #dcebe0; margin: 0; line-height: 1.6; }
    .section-kicker { color: #638171; font-size: .72rem; font-weight: 800; letter-spacing: .13em; text-transform: uppercase; }
    .muted-copy { color: #687b72; font-size: .9rem; line-height: 1.6; }
    [data-testid="stVerticalBlockBorderWrapper"] { border-color: #e1e9e2; border-radius: 16px; background: white; }
    .stButton > button, div[data-testid="stDownloadButton"] > button {
      border-radius: 11px; min-height: 2.9rem; font-weight: 750;
    }
    .stButton > button[kind="primary"] { background: #174d3b; border-color: #174d3b; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.page_link("app.py", label="← Back to EcoQuiz AI quiz home")
st.markdown(
    """
    <section class="profile-hero">
      <div class="section-kicker" style="color:#d7ef9b">Student setup / Step 1</div>
      <h1>Your academic profile</h1>
      <p>Choose the curriculum and semester that should guide your learning experience. This profile is currently kept in your active app session; no account or database is used.</p>
    </section>
    """,
    unsafe_allow_html=True,
)

try:
    catalog = load_curriculum_catalog(CATALOG_PATH)
except (FileNotFoundError, ValueError) as exc:
    st.error(f"Could not load the curriculum catalogue: {exc}")
    st.stop()

previous_profile = st.session_state.get("student_profile", {})

st.markdown('<div class="section-kicker">01 / Academic pathway</div>', unsafe_allow_html=True)
st.markdown("## Available curriculum")
st.markdown(
    '<p class="muted-copy">This is the only verified university curriculum currently loaded in the project. Other universities, branches, and school boards will appear after their curriculum records are reviewed and added.</p>',
    unsafe_allow_html=True,
)

program = catalog["program"]
curriculum = catalog["curriculum"]
source = catalog["source"]

with st.container(border=True):
    c1, c2 = st.columns(2)
    with c1:
        st.caption("UNIVERSITY / AUTHORITY")
        st.markdown(f"**{source['authority']}**")
        st.caption("DEGREE")
        st.markdown(f"**{program.get('degree_name', '—')}**")
        st.caption("BRANCH")
        st.markdown(f"**{program['branch_name']}**")
    with c2:
        st.caption("PROGRAMME")
        st.markdown(f"**{program['program_name']}**")
        st.caption("SCHEME")
        st.markdown(f"**{curriculum['scheme_name']}**")
        st.caption("ACADEMIC YEAR")
        st.markdown(f"**{curriculum['academic_year']}**")
    st.caption(f"Catalogue status: {curriculum['verification_status']} · Source: [official VTU scheme PDF]({source['source_url']})")

st.markdown('<div class="section-kicker">02 / Your details</div>', unsafe_allow_html=True)
st.markdown("## Set your semester")

left, right = st.columns(2, gap="large")
with left:
    student_name = st.text_input(
        "Name (optional)",
        value=previous_profile.get("student_name", ""),
        placeholder="Enter your name",
        key="profile_student_name",
    )
    institution_name = st.text_input(
        "College / institution (optional)",
        value=previous_profile.get("institution_name", ""),
        placeholder="Enter your college name",
        key="profile_institution_name",
    )
with right:
    semesters = get_available_semesters(catalog)
    previous_semester = previous_profile.get("semester")
    semester_index = semesters.index(previous_semester) if previous_semester in semesters else None
    semester = st.selectbox(
        "Current semester",
        options=semesters,
        index=semester_index,
        format_func=lambda value: f"Semester {value}",
        placeholder="Select your semester",
        key="profile_semester",
        help="Only semesters included in the currently verified catalogue are shown.",
    )

pathway_code = "COMMON"
if semester in (7, 8):
    pathway_options = get_pathway_options_for_semester(catalog, semester)
    codes = [item["pathway_code"] for item in pathway_options]
    existing_pathway = previous_profile.get("pathway_code")
    pathway_index = codes.index(existing_pathway) if existing_pathway in codes else None
    pathway_code = st.selectbox(
        "Final-year pathway",
        options=codes,
        index=pathway_index,
        format_func=lambda code: next(
            item["pathway_name"] for item in pathway_options if item["pathway_code"] == code
        ),
        placeholder="Choose Scheme A or Scheme B",
        key=f"profile_pathway_semester_{semester}",
        help="The VTU 2025 scheme defines separate Scheme A and Scheme B pathways for Semesters VII and VIII.",
    )
    st.info("Choose the pathway that applies to your academic registration. Scheme A and Scheme B have different final-year structures.")
else:
    st.caption("Semesters III–VI use the common curriculum pathway in this catalogue.")

if st.button("Save academic profile", type="primary", use_container_width=True):
    profile, errors = build_student_profile(
        catalog=catalog,
        semester=semester,
        pathway_code=pathway_code,
        student_name=student_name,
        institution_name=institution_name,
    )
    if errors:
        for error in errors:
            st.error(error)
    else:
        st.session_state["student_profile"] = profile
        st.success("Academic profile saved for this app session.")
        st.rerun()

saved_profile = st.session_state.get("student_profile")
if saved_profile:
    st.divider()
    st.markdown('<div class="section-kicker">03 / Profile summary</div>', unsafe_allow_html=True)
    st.markdown("## Saved academic profile")
    m1, m2, m3 = st.columns(3)
    m1.metric("Semester", saved_profile["semester_label"])
    m2.metric("Scheme", saved_profile["scheme_code"])
    m3.metric("Available course records", saved_profile["course_count"])
    st.markdown(
        f"**{saved_profile['program_name']}**  \n"
        f"{saved_profile['semester_label']} · {saved_profile['pathway_name']}  \n"
        f"{saved_profile['institution_name'] or 'Institution not specified'}"
    )

    active_courses = get_courses_for_profile(
        catalog, saved_profile["semester"], saved_profile["pathway_code"]
    )
    table_rows = []
    for course in active_courses:
        code = course.get("course_code") or course.get("slot_identifier") or "—"
        title = course.get("course_title", "Untitled course")
        if course.get("is_selection_slot"):
            title += " (selection slot)"
        table_rows.append(
            {
                "Course code / slot": code,
                "Course": title,
                "Category": course.get("course_category", "—"),
                "Credits": course.get("credit_points") if course.get("credit_points") is not None else course.get("credit_label", "—"),
            }
        )
    st.dataframe(table_rows, use_container_width=True, hide_index=True)
    st.caption("This is a course-level preview from the loaded scheme catalogue. Detailed units, topics, and learning outcomes are not part of this catalogue yet.")

    profile_json = json.dumps(saved_profile, indent=2, ensure_ascii=False)
    st.download_button(
        "Download profile JSON",
        data=profile_json,
        file_name="ecoquiz_student_profile.json",
        mime="application/json",
        use_container_width=True,
    )
    if st.button("Clear saved profile", type="secondary"):
        st.session_state.pop("student_profile", None)
        st.success("Profile cleared from this app session.")
        st.rerun()

st.divider()
st.caption("Privacy and storage: this prototype does not create a user account or write profile data to a server-side database. The saved profile lives in Streamlit session state and can be downloaded as JSON for your own copy.")
