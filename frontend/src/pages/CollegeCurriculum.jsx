import { useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  BadgeCheck,
  BookOpen,
  Clock3,
  GraduationCap,
  Layers3,
  LoaderCircle,
  Search,
} from 'lucide-react';
import { api } from '../api.js';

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
  if (loading) return <div className="syllabus-loading"><LoaderCircle className="spin" size={19} />Loading verified module details…</div>;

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
              <span className="module-summary-copy"><strong>Module {module.module_number}: {module.title}</strong><small>{module.topics.length} topic groups</small></span>
              <span className="module-hours">{module.hours} hrs</span>
            </summary>
            <div className="module-topic-list">{module.topics.map((topic) => <span className="module-topic" key={topic}>{topic}</span>)}</div>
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

export default function CollegeCurriculum({ profile, onOpenProfile, onClearProfile }) {
  const [courses, setCourses] = useState([]);
  const [loadingCourses, setLoadingCourses] = useState(false);
  const [loadingSyllabus, setLoadingSyllabus] = useState(false);
  const [selectedCourse, setSelectedCourse] = useState(null);
  const [selectedSyllabus, setSelectedSyllabus] = useState(null);
  const [selectedSyllabusSource, setSelectedSyllabusSource] = useState(null);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All courses');
  const [error, setError] = useState('');

  useEffect(() => {
    if (profile?.education_system !== 'UNIVERSITY') {
      setCourses([]);
      setLoadingCourses(false);
      setSelectedCourse(null);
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
  }, [profile?.education_system, profile?.semester, profile?.pathway_code]);

  const categoryOptions = useMemo(
    () => ['All courses', ...new Set(courses.map((course) => course.course_category).filter(Boolean).sort())],
    [courses],
  );
  const filteredCourses = useMemo(() => {
    const query = search.trim().toLowerCase();
    return courses.filter((course) => {
      const matchesCategory = category === 'All courses' || course.course_category === category;
      const matchesQuery = !query || [course.course_code, course.course_title, course.course_category]
        .filter(Boolean).some((value) => String(value).toLowerCase().includes(query));
      return matchesCategory && matchesQuery;
    });
  }, [courses, search, category]);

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

  if (profile?.education_system !== 'UNIVERSITY') {
    return (
      <>
        <section className="page-heading-row">
          <div><div className="eyebrow">COLLEGE LEARNING PATH</div><h1>College curriculum</h1><p className="page-lede">Browse your university courses and verified modules independently from school curriculum.</p></div>
        </section>
        <section className="panel curriculum-empty-panel">
          <div className="empty-icon"><GraduationCap size={23} /></div>
          <h3>No college profile is active</h3>
          <p>Create or switch to a college profile to load the subjects for your semester and pathway.</p>
          <button className="button button-primary" type="button" onClick={() => onOpenProfile('UNIVERSITY')}>Set up college profile <ArrowRight size={15} /></button>
        </section>
      </>
    );
  }

  return (
    <>
      <section className="page-heading-row">
        <div>
          <div className="eyebrow">COLLEGE LEARNING PATH / SUBJECT LIBRARY</div>
          <h1>{profile.semester_label} curriculum</h1>
          <p className="page-lede">{profile.program_name}. Browse course records and open only those detailed syllabi that match the selected scheme and semester.</p>
        </div>
        <div className="catalogue-seal"><GraduationCap size={17} /><span>COLLEGE<br />CURRICULUM</span></div>
      </section>
      {error && <div className="alert alert-error"><AlertCircle size={16} />{error}</div>}
      <section className="panel course-panel subject-browser-panel">
        <div className="panel-heading">
          <div><div className="eyebrow">{profile.semester_label.toUpperCase()} / SUBJECT LIBRARY</div><h3>{selectedCourse ? 'Course details' : 'Select a subject'}</h3></div>
          <div className="college-curriculum-actions">
            <button className="text-button" type="button" onClick={() => onOpenProfile('UNIVERSITY')}>Edit academic profile <ArrowUpRight size={15} /></button>
            <button className="text-button danger-text" type="button" onClick={onClearProfile}>Clear profile</button>
          </div>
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
              <select value={category} onChange={(event) => setCategory(event.target.value)} aria-label="Filter by course category">{categoryOptions.map((value) => <option key={value}>{value}</option>)}</select>
            </div>
            <div className="subject-result-label"><span>{filteredCourses.length} courses shown</span><span>Open a course to view syllabus status</span></div>
            {filteredCourses.length ? <div className="subject-grid">{filteredCourses.map((course) => <SubjectCard key={course.course_code || course.slot_identifier} course={course} onSelect={openCourse} />)}</div> : <div className="empty-state compact-empty"><div className="empty-icon"><Search size={21} /></div><h3>No courses found</h3><p>Try another course name, code or category.</p></div>}
            <div className="course-panel-footer"><span>Module data is displayed only where the course and semester match the verified detailed syllabus.</span></div>
          </>
        )}
      </section>
    </>
  );
}
