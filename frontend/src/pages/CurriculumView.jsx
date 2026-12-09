import { useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  BadgeCheck,
  BookOpen,
  CheckCircle2,
  Clock3,
  GraduationCap,
  Layers3,
  LoaderCircle,
  Search,
  X,
} from 'lucide-react';
import { api } from '../api.js';
import { SchoolProfileForm, SchoolProfilePreview } from './SchoolEducation.jsx';

function StatusLabel({ status, count }) {
  if (status === 'AVAILABLE') return <span className="syllabus-status available">{count} modules available</span>;
  if (status === 'PENDING_REVIEW') return <span className="syllabus-status review">Verification pending</span>;
  if (status === 'NOT_APPLICABLE') return <span className="syllabus-status muted">Selection slot</span>;
  return <span className="syllabus-status muted">Syllabus not imported</span>;
}

function SubjectCard({ course, onSelect }) {
  const key = course.course_code || course.slot_identifier;
  return (
    <button className="subject-card" type="button" onClick={() => onSelect(course)}>
      <div className="subject-card-top">
        <span className="subject-code">{course.course_code || course.slot_identifier}</span>
        <span className="subject-category">{course.course_category || 'COURSE'}</span>
      </div>
      <h3>{course.course_title}</h3>
      <div className="subject-card-bottom">
        <StatusLabel status={course.syllabus_status} count={course.syllabus_module_count} />
        <span className="subject-open">Open <ArrowRight size={13} /></span>
      </div>
      <span className="sr-only">Open course {course.course_title} ({key})</span>
    </button>
  );
}

function CourseSyllabus({ course, syllabus, source, loading, onBack }) {
  if (loading) {
    return <div className="syllabus-loading"><LoaderCircle className="spin" size={19} />Loading verified module details…</div>;
  }

  if (!syllabus) {
    const isReview = course.syllabus_status === 'PENDING_REVIEW';
    const isSlot = course.syllabus_status === 'NOT_APPLICABLE';
    return (
      <section className="panel syllabus-unavailable-panel">
        <button className="back-link" type="button" onClick={onBack}><ArrowLeft size={14} /> Back to subjects</button>
        <div className="syllabus-unavailable-icon"><BookOpen size={23} /></div>
        <div className="eyebrow">{course.course_code || course.slot_identifier} / {course.course_category}</div>
        <h2>{course.course_title}</h2>
        <StatusLabel status={course.syllabus_status} count={course.syllabus_module_count} />
        <p>{course.syllabus_note}</p>
        {isReview && <p className="syllabus-caution">This record is intentionally withheld. The course-level scheme and detailed syllabus document do not agree on the semester, so displaying its topics as verified would be misleading.</p>}
        {isSlot && <p className="syllabus-caution">This catalogue row represents a choice to be made by the student or institution. Select a fixed course only when the relevant option is available.</p>}
        <a className="source-link" href="https://vtu.ac.in/en/b-e-scheme-syllabus/" target="_blank" rel="noreferrer">Check the VTU scheme and syllabus page <ArrowUpRight size={14} /></a>
      </section>
    );
  }

  return (
    <section className="panel syllabus-detail-panel">
      <button className="back-link" type="button" onClick={onBack}><ArrowLeft size={14} /> Back to subjects</button>
      <div className="syllabus-title-row">
        <div>
          <div className="eyebrow">{syllabus.course_code} / SEMESTER {syllabus.semester}</div>
          <h2>{syllabus.course_title}</h2>
          <p>Module-wise topics from the loaded VTU 2025 Scheme syllabus.</p>
        </div>
        <span className="verified-syllabus"><BadgeCheck size={14} /> VERIFIED SOURCE</span>
      </div>
      <div className="syllabus-stats-row">
        <span><Layers3 size={14} /> {syllabus.modules.length} modules</span>
        <span><Clock3 size={14} /> {syllabus.modules.reduce((sum, module) => sum + (module.hours || 0), 0)} scheduled hours</span>
        <span><BookOpen size={14} /> {course.course_category}</span>
      </div>
      <div className="module-list">
        {syllabus.modules.map((module) => (
          <details className="module-card" key={module.module_number}>
            <summary>
              <span className="module-number">{String(module.module_number).padStart(2, '0')}</span>
              <span className="module-summary-copy">
                <strong>Module {module.module_number}: {module.title}</strong>
                <small>{module.topics.length} topic groups</small>
              </span>
              <span className="module-hours">{module.hours} hrs</span>
            </summary>
            <div className="module-topic-list">
              {module.topics.map((topic) => <span className="module-topic" key={topic}>{topic}</span>)}
            </div>
          </details>
        ))}
      </div>
      <div className="syllabus-source-note">
        <BadgeCheck size={15} />
        <span>Source: {source?.source_title || 'VTU 2025 Scheme syllabus'} · Retrieved {source?.retrieved_on || 'date not recorded'}</span>
        {source?.source_url && <a href={source.source_url} target="_blank" rel="noreferrer">Open PDF <ArrowUpRight size={12} /></a>}
      </div>
      <p className="syllabus-quiz-note">Subject-wise quiz questions are not linked to these modules yet. That mapping will be a separate implementation step.</p>
    </section>
  );
}

function CurriculumView({ curriculum, educationOptions, profile, onProfileSaved, onClearProfile }) {
  const [mode, setMode] = useState(profile ? 'preview' : 'setup');
  const [educationSystem, setEducationSystem] = useState(profile?.education_system || 'UNIVERSITY');
  const [studentName, setStudentName] = useState(profile?.student_name || '');
  const [institutionName, setInstitutionName] = useState(profile?.institution_name || '');
  const [semester, setSemester] = useState(profile?.semester || '');
  const [pathway, setPathway] = useState(profile?.pathway_code || '');
  const [courses, setCourses] = useState([]);
  const [saving, setSaving] = useState(false);
  const [loadingCourses, setLoadingCourses] = useState(false);
  const [loadingSyllabus, setLoadingSyllabus] = useState(false);
  const [selectedCourse, setSelectedCourse] = useState(null);
  const [selectedSyllabus, setSelectedSyllabus] = useState(null);
  const [selectedSyllabusSource, setSelectedSyllabusSource] = useState(null);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All courses');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const semesterRecord = useMemo(
    () => curriculum.semesters.find((item) => item.semester === Number(semester)),
    [curriculum.semesters, semester],
  );
  const pathways = semesterRecord?.pathways || [];
  const categoryOptions = useMemo(
    () => ['All courses', ...new Set(courses.map((course) => course.course_category).filter(Boolean).sort())],
    [courses],
  );
  const isSchoolProfile = profile?.education_system === 'SCHOOL';

  const filteredCourses = useMemo(() => {
    const query = search.trim().toLowerCase();
    return courses.filter((course) => {
      const matchesCategory = category === 'All courses' || course.course_category === category;
      const matchesQuery = !query || [course.course_code, course.course_title, course.course_category]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(query));
      return matchesCategory && matchesQuery;
    });
  }, [courses, search, category]);

  useEffect(() => {
    if (profile?.education_system) {
      setEducationSystem(profile.education_system);
      setMode('preview');
      setStudentName(profile.student_name || '');
      setInstitutionName(profile.institution_name || '');
      setSemester(profile.semester || '');
      setPathway(profile.pathway_code || '');
    }
  }, [profile?.education_system, profile?.curriculum_code, profile?.grade_code, profile?.semester]);

  useEffect(() => {
    if (semesterRecord?.pathways?.length === 1) setPathway(semesterRecord.pathways[0].pathway_code);
    else if (semesterRecord?.pathways?.length > 1 && !semesterRecord.pathways.some((item) => item.pathway_code === pathway)) setPathway('');
  }, [semesterRecord, pathway]);

  useEffect(() => {
    if (mode !== 'preview' || !profile || profile.education_system === 'SCHOOL') {
      setCourses([]);
      setLoadingCourses(false);
      return undefined;
    }
    let active = true;
    setLoadingCourses(true);
    setError('');
    setSelectedCourse(null);
    setSelectedSyllabus(null);
    setSelectedSyllabusSource(null);
    api.courses(profile.semester, profile.pathway_code)
      .then((result) => { if (active) setCourses(result.courses || []); })
      .catch((loadError) => { if (active) setError(loadError.message || 'Could not load courses.'); })
      .finally(() => { if (active) setLoadingCourses(false); });
    return () => { active = false; };
  }, [mode, profile?.education_system, profile?.semester, profile?.pathway_code]);

  async function handleCollegeSubmit(event) {
    event.preventDefault();
    setError('');
    setNotice('');
    setSaving(true);
    try {
      const response = await api.saveProfile({
        semester: Number(semester),
        pathway_code: pathway || null,
        student_name: studentName.trim(),
        institution_name: institutionName.trim(),
      });
      onProfileSaved(response.profile, response.courses);
      setCourses(response.courses || []);
      setSelectedCourse(null);
      setSelectedSyllabus(null);
      setSelectedSyllabusSource(null);
      setMode('preview');
      setNotice('College academic profile has been saved in this browser.');
    } catch (saveError) {
      setError(saveError.message || 'Could not save your academic profile.');
    } finally {
      setSaving(false);
    }
  }

  async function openCourse(course) {
    setSelectedCourse(course);
    setSelectedSyllabus(null);
    setSelectedSyllabusSource(null);
    setError('');
    if (course.syllabus_status !== 'AVAILABLE' || !course.course_code) return;

    setLoadingSyllabus(true);
    try {
      const response = await api.courseSyllabus(profile.semester, profile.pathway_code, course.course_code);
      setSelectedSyllabus(response.syllabus);
      setSelectedSyllabusSource(response.source || null);
    } catch (loadError) {
      setError(loadError.message || 'Could not load this syllabus.');
    } finally {
      setLoadingSyllabus(false);
    }
  }

  function backToSubjects() {
    setSelectedCourse(null);
    setSelectedSyllabus(null);
    setSelectedSyllabusSource(null);
    setError('');
  }

  function clearCurrentProfile() {
    onClearProfile();
    setCourses([]);
    setSelectedCourse(null);
    setSelectedSyllabus(null);
    setSelectedSyllabusSource(null);
    setMode('setup');
    setNotice('Academic profile cleared from this browser.');
  }

  return (
    <>
      <section className="page-heading-row">
        <div>
          <div className="eyebrow">CURRICULUM / SCHOOL + COLLEGE</div>
          <h1>{isSchoolProfile && mode === 'preview' ? 'School learning profile' : 'Your learning pathway'}</h1>
          <p className="page-lede">EcoQuiz AI supports school learners across CBSE, CISCE and Karnataka State Board, alongside the existing VTU engineering pathway.</p>
        </div>
        <div className="catalogue-seal"><BadgeCheck size={17} /><span>VERSIONED<br />CURRICULA</span></div>
      </section>

      {educationSystem === 'UNIVERSITY' && !(isSchoolProfile && mode === 'preview') && (
        <section className="catalogue-banner">
          <div className="catalogue-banner-icon"><GraduationCap size={25} /></div>
          <div className="catalogue-banner-copy"><span>{curriculum.source.authority}</span><strong>{curriculum.program.program_name}</strong><small>{curriculum.curriculum.scheme_name} · Academic year {curriculum.curriculum.academic_year}</small></div>
          <a className="source-link" href={curriculum.source.source_url} target="_blank" rel="noreferrer">View VTU scheme <ArrowUpRight size={14} /></a>
        </section>
      )}

      {notice && <div className="alert alert-success"><CheckCircle2 size={17} />{notice}<button onClick={() => setNotice('')} aria-label="Dismiss notice"><X size={15} /></button></div>}
      {error && <div className="alert alert-error"><AlertCircle size={17} />{error}<button onClick={() => setError('')} aria-label="Dismiss error"><X size={15} /></button></div>}

      <div className="section-tabs">
        {profile && !(isSchoolProfile) && <button className={mode === 'preview' ? 'selected' : ''} onClick={() => setMode('preview')}>Browse subjects</button>}
        {profile && isSchoolProfile && <button className={mode === 'preview' ? 'selected' : ''} onClick={() => setMode('preview')}>Profile overview</button>}
        <button className={mode === 'setup' ? 'selected' : ''} onClick={() => setMode('setup')}>{profile ? 'Edit academic profile' : 'Set up profile'}</button>
      </div>

      {mode === 'setup' ? (
        <>
          <section className="education-type-picker">
            <button type="button" className={`education-type-card ${educationSystem === 'SCHOOL' ? 'selected' : ''}`} onClick={() => { setEducationSystem('SCHOOL'); setError(''); }} aria-pressed={educationSystem === 'SCHOOL'}>
              <span className="education-type-icon school-tone"><School size={21} /></span>
              <span><strong>School student</strong><small>CBSE · CISCE (ICSE/ISC) · Karnataka State Board</small></span>
            </button>
            <button type="button" className={`education-type-card ${educationSystem === 'UNIVERSITY' ? 'selected' : ''}`} onClick={() => { setEducationSystem('UNIVERSITY'); setError(''); }} aria-pressed={educationSystem === 'UNIVERSITY'}>
              <span className="education-type-icon college-tone"><GraduationCap size={21} /></span>
              <span><strong>College student</strong><small>Currently loaded: VTU B.E. AIML 2025 scheme</small></span>
            </button>
          </section>

          {educationSystem === 'SCHOOL' ? (
            <SchoolProfileForm
              educationOptions={educationOptions}
              profile={isSchoolProfile ? profile : { student_name: studentName, institution_name: institutionName }}
              onSaved={(schoolProfile) => { onProfileSaved(schoolProfile, []); setCourses([]); setMode('preview'); }}
            />
          ) : (
            <section className="panel profile-form-panel">
              <div className="panel-heading"><div><div className="eyebrow">COLLEGE SETUP / STEP 01</div><h3>Choose your university pathway</h3></div><span className="panel-index">NO ACCOUNT REQUIRED</span></div>
              <p className="panel-copy">The current college catalogue contains VTU B.E. Artificial Intelligence and Machine Learning, 2025 scheme. Other universities and programmes can be added through the same versioned catalogue format.</p>
              <form onSubmit={handleCollegeSubmit}>
                <div className="form-grid">
                  <label className="field"><span>Your name <small>OPTIONAL</small></span><input value={studentName} onChange={(event) => setStudentName(event.target.value)} placeholder="Enter your name" maxLength={100} /></label>
                  <label className="field"><span>College / institution <small>OPTIONAL</small></span><input value={institutionName} onChange={(event) => setInstitutionName(event.target.value)} placeholder="Enter your institution" maxLength={180} /></label>
                  <label className="field"><span>Current semester</span><select value={semester} onChange={(event) => setSemester(event.target.value)} required><option value="">Select semester</option>{curriculum.semesters.map((item) => <option key={item.semester} value={item.semester}>{item.label}</option>)}</select></label>
                  {pathways.length > 1 && <label className="field"><span>Final-year pathway</span><select value={pathway} onChange={(event) => setPathway(event.target.value)} required><option value="">Choose pathway</option>{pathways.map((item) => <option key={item.pathway_code} value={item.pathway_code}>{item.pathway_name.split('—')[0].trim()}</option>)}</select><small className="field-hint">Choose the pathway that applies to your academic registration.</small></label>}
                </div>
                {semesterRecord && pathways.length > 1 && <div className="pathway-explainer"><AlertCircle size={16} /><span>{pathways.find((item) => item.pathway_code === pathway)?.pathway_name || 'Scheme A and Scheme B have different final-year structures. Select the one applicable to you.'}</span></div>}
                <div className="form-footer"><span><span className="secure-dot" /> Stored locally in this browser · No database</span><button className="button button-primary" type="submit" disabled={saving || !semester || (pathways.length > 1 && !pathway)}>{saving ? <><LoaderCircle className="spin" size={16} /> Saving</> : <>Save college profile <ArrowRight size={15} /></>}</button></div>
              </form>
            </section>
          )}
        </>
      ) : isSchoolProfile ? (
        <SchoolProfilePreview
          profile={profile}
          onEdit={() => { setEducationSystem('SCHOOL'); setMode('setup'); }}
          onClearProfile={clearCurrentProfile}
        />
      ) : profile ? (
        <section className="panel course-panel subject-browser-panel">
          <div className="panel-heading">
            <div><div className="eyebrow">{profile.semester_label.toUpperCase()} / SUBJECT LIBRARY</div><h3>{selectedCourse ? 'Course details' : 'Select a subject'}</h3></div>
            <button className="text-button" onClick={() => { setEducationSystem('UNIVERSITY'); setMode('setup'); }}>Edit academic profile <ArrowUpRight size={15} /></button>
          </div>
          <div className="course-metadata">
            <div><span>PROGRAMME</span><strong>{profile.program_name}</strong></div>
            <div><span>PATHWAY</span><strong>{profile.pathway_code === 'COMMON' ? 'Common' : `Scheme ${profile.pathway_code}`}</strong></div>
            <div><span>COURSES</span><strong>{courses.length || profile.course_count}</strong></div>
          </div>

          {selectedCourse ? (
            <CourseSyllabus course={selectedCourse} syllabus={selectedSyllabus} source={selectedSyllabusSource} loading={loadingSyllabus} onBack={backToSubjects} />
          ) : loadingCourses ? (
            <div className="syllabus-loading"><LoaderCircle className="spin" size={19} />Loading your subjects…</div>
          ) : (
            <>
              <div className="subject-toolbar">
                <label className="subject-search"><Search size={15} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search course name or code" /></label>
                <select value={category} onChange={(event) => setCategory(event.target.value)} aria-label="Filter by course category">{categoryOptions.map((value) => <option key={value} value={value}>{value}</option>)}</select>
              </div>
              <div className="subject-result-label"><span>{filteredCourses.length} courses shown</span><span>Click a course to view its syllabus status</span></div>
              {filteredCourses.length ? <div className="subject-grid">{filteredCourses.map((course) => <SubjectCard key={course.course_code || course.slot_identifier} course={course} onSelect={openCourse} />)}</div> : <div className="empty-state compact-empty"><div className="empty-icon"><Search size={21} /></div><h3>No courses found</h3><p>Try another course name, code or category.</p></div>}
              <div className="course-panel-footer"><span>Module data is only shown where the course and semester match the verified detailed syllabus. Other records remain visible as scheme-level subjects.</span><button className="text-button danger-text" onClick={clearCurrentProfile}>Clear profile</button></div>
            </>
          )}
        </section>
      ) : (
        <div className="empty-state"><div className="empty-icon"><GraduationCap size={23} /></div><h3>No academic profile saved yet</h3><p>Choose school or college education, then select the applicable board or university pathway.</p><button className="button button-primary" onClick={() => setMode('setup')}>Set up profile <ArrowRight size={15} /></button></div>
      )}

      {(!isSchoolProfile || mode === 'setup' && educationSystem === 'UNIVERSITY') && (
        <div className="coverage-note"><AlertCircle size={16} /><span>College subject and module coverage currently applies only to the verified VTU AIML catalogue. The first school curriculum reference import is CBSE Class 6, 2026–27, English medium; other school selections remain profile-only.</span></div>
      )}
    </>
  );
}
export default CurriculumView;
