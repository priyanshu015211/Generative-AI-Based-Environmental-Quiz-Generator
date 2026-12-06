import { useEffect, useMemo, useState } from 'react';
import { AlertCircle, ArrowRight, ArrowUpRight, BadgeCheck, GraduationCap, LoaderCircle, CheckCircle2, X } from 'lucide-react';
import { api } from '../api.js';

function CurriculumView({ curriculum, profile, onProfileSaved, onClearProfile }) {
  const [mode, setMode] = useState(profile ? 'preview' : 'setup');
  const [studentName, setStudentName] = useState(profile?.student_name || '');
  const [institutionName, setInstitutionName] = useState(profile?.institution_name || '');
  const [semester, setSemester] = useState(profile?.semester || '');
  const [pathway, setPathway] = useState(profile?.pathway_code || '');
  const [courses, setCourses] = useState([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const semesterRecord = useMemo(
    () => curriculum.semesters.find((item) => item.semester === Number(semester)),
    [curriculum.semesters, semester],
  );
  const pathways = semesterRecord?.pathways || [];

  useEffect(() => {
    if (semesterRecord?.pathways?.length === 1) setPathway(semesterRecord.pathways[0].pathway_code);
    else if (semesterRecord?.pathways?.length > 1 && !semesterRecord.pathways.some((item) => item.pathway_code === pathway)) setPathway('');
  }, [semesterRecord, pathway]);

  useEffect(() => {
    if (mode === 'preview' && profile) {
      api.courses(profile.semester, profile.pathway_code)
        .then((result) => setCourses(result.courses || []))
        .catch((loadError) => setError(loadError.message));
    }
  }, [mode, profile]);

  async function handleSubmit(event) {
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
      setMode('preview');
      setNotice('Your academic profile has been saved in this browser.');
    } catch (saveError) {
      setError(saveError.message || 'Could not save your academic profile.');
    } finally {
      setSaving(false);
    }
  }

  const currentProfile = profile;

  return (
    <>
      <section className="page-heading-row">
        <div><div className="eyebrow">CURRICULUM / VTU ENGINEERING</div><h1>My curriculum</h1><p className="page-lede">Set your academic context and browse the course records available in the verified catalogue.</p></div>
        <div className="catalogue-seal"><BadgeCheck size={17} /><span>OFFICIAL SOURCE<br />CATALOGUE SEED</span></div>
      </section>

      <section className="catalogue-banner">
        <div className="catalogue-banner-icon"><GraduationCap size={25} /></div>
        <div className="catalogue-banner-copy"><span>{curriculum.source.authority}</span><strong>{curriculum.program.program_name}</strong><small>{curriculum.curriculum.scheme_name} · Academic year {curriculum.curriculum.academic_year}</small></div>
        <a className="source-link" href={curriculum.source.source_url} target="_blank" rel="noreferrer">View VTU source <ArrowUpRight size={14} /></a>
      </section>

      {notice && <div className="alert alert-success"><CheckCircle2 size={17} />{notice}<button onClick={() => setNotice('')}><X size={15} /></button></div>}
      {error && <div className="alert alert-error"><AlertCircle size={17} />{error}<button onClick={() => setError('')}><X size={15} /></button></div>}

      <div className="section-tabs">
        <button className={mode === 'preview' && profile ? 'selected' : ''} onClick={() => setMode(profile ? 'preview' : 'setup')}>Course preview</button>
        <button className={mode === 'setup' ? 'selected' : ''} onClick={() => setMode('setup')}>{profile ? 'Edit profile' : 'Set up profile'}</button>
      </div>

      {mode === 'setup' ? (
        <section className="panel profile-form-panel">
          <div className="panel-heading"><div><div className="eyebrow">STUDENT SETUP / STEP 01</div><h3>Choose your academic pathway</h3></div><span className="panel-index">NO ACCOUNT REQUIRED</span></div>
          <p className="panel-copy">Only the loaded curriculum is selectable at this stage. More universities, branches and school boards will be added after their source data is verified.</p>
          <form onSubmit={handleSubmit}>
            <div className="form-grid">
              <label className="field"><span>Your name <small>OPTIONAL</small></span><input value={studentName} onChange={(event) => setStudentName(event.target.value)} placeholder="e.g. Priyanshu" maxLength={100} /></label>
              <label className="field"><span>College / institution <small>OPTIONAL</small></span><input value={institutionName} onChange={(event) => setInstitutionName(event.target.value)} placeholder="Enter your institution" maxLength={180} /></label>
              <label className="field"><span>Current semester</span><select value={semester} onChange={(event) => setSemester(event.target.value)} required><option value="">Select semester</option>{curriculum.semesters.map((item) => <option key={item.semester} value={item.semester}>{item.label}</option>)}</select></label>
              {pathways.length > 1 && <label className="field"><span>Final-year pathway</span><select value={pathway} onChange={(event) => setPathway(event.target.value)} required><option value="">Choose pathway</option>{pathways.map((item) => <option key={item.pathway_code} value={item.pathway_code}>{item.pathway_name.split('—')[0].trim()}</option>)}</select><small className="field-hint">Choose the pathway that applies to your academic registration.</small></label>}
            </div>
            {semesterRecord && pathways.length > 1 && <div className="pathway-explainer"><AlertCircle size={16} /><span>{pathways.find((item) => item.pathway_code === pathway)?.pathway_name || 'Scheme A and Scheme B have different final-year structures. Select the one applicable to you.'}</span></div>}
            <div className="form-footer"><span><span className="secure-dot" /> Stored locally in this browser · No database</span><button className="button button-primary" type="submit" disabled={saving || !semester || (pathways.length > 1 && !pathway)}>{saving ? <><LoaderCircle className="spin" size={16} /> Saving</> : <>Save academic profile <ArrowRight size={15} /></>}</button></div>
          </form>
        </section>
      ) : currentProfile ? (
        <section className="panel course-panel">
          <div className="panel-heading"><div><div className="eyebrow">{currentProfile.semester_label.toUpperCase()} / COURSE CATALOGUE</div><h3>{currentProfile.pathway_name.split('—')[0].trim()} curriculum</h3></div><button className="text-button" onClick={() => setMode('setup')}>Edit details <ArrowUpRight size={15} /></button></div>
          <div className="course-metadata">
            <div><span>PROGRAMME</span><strong>{currentProfile.program_name}</strong></div>
            <div><span>SCHEME</span><strong>{currentProfile.scheme_code}</strong></div>
            <div><span>COURSE RECORDS</span><strong>{courses.length}</strong></div>
          </div>
          <div className="course-table-wrap">
            <table className="course-table"><thead><tr><th>COURSE CODE / SLOT</th><th>COURSE TITLE</th><th>CATEGORY</th><th>CREDITS</th></tr></thead><tbody>
              {courses.map((course) => <tr key={`${course.course_code || course.slot_identifier}-${course.pathway_code}`}><td><span className="course-code">{course.course_code || course.slot_identifier}</span></td><td>{course.course_title}{course.is_selection_slot && <span className="selection-tag">SELECTION SLOT</span>}</td><td>{course.course_category || '—'}</td><td>{course.credit_points ?? course.credit_label ?? '—'}</td></tr>)}
            </tbody></table>
          </div>
          <div className="course-panel-footer"><span>Course-level records only. Detailed units, topics and outcomes are not included in this catalogue yet.</span><button className="text-button danger-text" onClick={() => { onClearProfile(); setCourses([]); setMode('setup'); setNotice('Academic profile cleared from this browser.'); }}>Clear profile</button></div>
        </section>
      ) : (
        <div className="empty-state"><div className="empty-icon"><GraduationCap size={23} /></div><h3>No academic profile saved yet</h3><p>Set your semester to see the applicable VTU AIML course list.</p><button className="button button-primary" onClick={() => setMode('setup')}>Set up profile <ArrowRight size={15} /></button></div>
      )}

      <div className="coverage-note"><AlertCircle size={16} /><span>{curriculum.coverage_note} Scheme A and Scheme B are kept separate for semesters VII and VIII.</span></div>
    </>
  );
}

export default CurriculumView;
