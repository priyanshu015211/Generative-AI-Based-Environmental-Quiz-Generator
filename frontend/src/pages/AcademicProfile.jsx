import { useEffect, useMemo, useState } from 'react';
import { AlertCircle, ArrowRight, CheckCircle2, GraduationCap, LoaderCircle, School, X } from 'lucide-react';
import { api } from '../api.js';
import { SchoolProfileForm } from './SchoolEducation.jsx';

export default function AcademicProfile({ curriculum, educationOptions, profile, initialEducationSystem = 'UNIVERSITY', onProfileSaved }) {
  const [educationSystem, setEducationSystem] = useState(initialEducationSystem || profile?.education_system || 'UNIVERSITY');
  const [studentName, setStudentName] = useState(profile?.student_name || '');
  const [institutionName, setInstitutionName] = useState(profile?.institution_name || '');
  const [schemeCode, setSchemeCode] = useState(profile?.scheme_code || '2025');
  const [semester, setSemester] = useState(profile?.semester ? String(profile.semester) : '');
  const [pathway, setPathway] = useState(profile?.pathway_code || '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    setEducationSystem(initialEducationSystem || profile?.education_system || 'UNIVERSITY');
    setStudentName(profile?.student_name || '');
    setInstitutionName(profile?.institution_name || '');
    setSchemeCode(profile?.scheme_code || '2025');
    setSemester(profile?.semester ? String(profile.semester) : '');
    setPathway(profile?.pathway_code || '');
  }, [profile?.education_system, profile?.curriculum_code, profile?.grade_code, profile?.semester, profile?.pathway_code, profile?.scheme_code, initialEducationSystem]);

  const collegeSemesters = schemeCode === '2022'
    ? [{ semester: 5, label: 'Semester 5 — BCS508 Environmental Studies and E-Waste Management', pathways: [{ pathway_code: 'COMMON', pathway_name: 'Common BCS508 course' }] }]
    : curriculum.semesters;
  const semesterRecord = useMemo(
    () => collegeSemesters.find((item) => item.semester === Number(semester)),
    [collegeSemesters, semester],
  );
  const pathways = semesterRecord?.pathways || [];

  useEffect(() => {
    if (pathways.length === 1) setPathway(pathways[0].pathway_code);
    else if (pathways.length > 1 && !pathways.some((item) => item.pathway_code === pathway)) setPathway('');
  }, [semesterRecord]);

  async function handleCollegeSubmit(event) {
    event.preventDefault();
    setError('');
    setSaving(true);
    try {
      const response = await api.saveProfile({
        semester: Number(semester),
        scheme_code: schemeCode,
        pathway_code: pathway || null,
        student_name: studentName.trim(),
        institution_name: institutionName.trim(),
      });
      onProfileSaved(response.profile, response.courses || []);
    } catch (saveError) {
      setError(saveError.message || 'Could not save your college academic profile.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <section className="page-heading-row">
        <div>
          <div className="eyebrow">ACADEMIC PROFILE / SETUP</div>
          <h1>Set up your learning profile</h1>
          <p className="page-lede">Choose the education system that matches your current studies. School and college curricula are maintained separately.</p>
        </div>
        <div className="catalogue-seal"><GraduationCap size={17} /><span>SCHOOL +<br />COLLEGE</span></div>
      </section>

      {error && <div className="alert alert-error"><AlertCircle size={16} />{error}<button type="button" onClick={() => setError('')} aria-label="Dismiss error"><X size={15} /></button></div>}

      <section className="education-type-picker">
        <button
          type="button"
          className={`education-type-card ${educationSystem === 'SCHOOL' ? 'selected' : ''}`}
          onClick={() => { setEducationSystem('SCHOOL'); setError(''); }}
          aria-pressed={educationSystem === 'SCHOOL'}
        >
          <span className="education-type-icon school-tone"><School size={21} /></span>
          <span><strong>School student</strong><small>CBSE · CISCE (ICSE/ISC) · Karnataka State Board</small></span>
        </button>
        <button
          type="button"
          className={`education-type-card ${educationSystem === 'UNIVERSITY' ? 'selected' : ''}`}
          onClick={() => { setEducationSystem('UNIVERSITY'); setError(''); }}
          aria-pressed={educationSystem === 'UNIVERSITY'}
        >
          <span className="education-type-icon college-tone"><GraduationCap size={21} /></span>
          <span><strong>College student</strong><small>VTU B.E. AIML · 2025 general EVS / 2022 BCS508 mapped option</small></span>
        </button>
      </section>

      {educationSystem === 'SCHOOL' ? (
        <SchoolProfileForm
          educationOptions={educationOptions}
          profile={profile?.education_system === 'SCHOOL' ? profile : { student_name: studentName, institution_name: institutionName }}
          onSaved={(schoolProfile) => onProfileSaved(schoolProfile, [])}
        />
      ) : (
        <section className="panel profile-form-panel">
          <div className="panel-heading">
            <div><div className="eyebrow">COLLEGE SETUP / STEP 01</div><h3>Choose your university pathway</h3></div>
            <span className="panel-index">PROFILE DETAILS</span>
          </div>
          <p className="panel-copy">Choose the scheme that matches your university registration. The 2025 profile provides general college EVS practice. The 2022 profile has a verified BCS508 Environmental Studies and E-Waste Management mapping for Semester V only.</p>
          <form onSubmit={handleCollegeSubmit}>
            <div className="form-grid">
              <label className="field">
                <span>VTU scheme</span>
                <select value={schemeCode} onChange={(event) => { setSchemeCode(event.target.value); setSemester(''); setPathway(''); }} required>
                  <option value="2025">2025 Scheme — general college EVS</option>
                  <option value="2022">2022 Scheme — BCS508 mapped EVS (Semester V)</option>
                </select>
              </label>
              <label className="field">
                <span>Your name <small>OPTIONAL</small></span>
                <input value={studentName} onChange={(event) => setStudentName(event.target.value)} placeholder="Enter your name" maxLength={100} />
              </label>
              <label className="field">
                <span>College / institution <small>OPTIONAL</small></span>
                <input value={institutionName} onChange={(event) => setInstitutionName(event.target.value)} placeholder="Enter your institution" maxLength={180} />
              </label>
              <label className="field">
                <span>Current semester</span>
                <select value={semester} onChange={(event) => setSemester(event.target.value)} required>
                  <option value="">Select semester</option>
                  {collegeSemesters.map((item) => <option key={item.semester} value={item.semester}>{item.label}</option>)}
                </select>
              </label>
              {schemeCode === '2022' && <div className="coverage-note"><CheckCircle2 size={15} /><span>2022 Scheme coverage is intentionally limited to Semester V BCS508. Other 2022 semesters are not currently imported into EcoQuiz AI.</span></div>}
              {pathways.length > 1 && (
                <label className="field">
                  <span>Final-year pathway</span>
                  <select value={pathway} onChange={(event) => setPathway(event.target.value)} required>
                    <option value="">Choose pathway</option>
                    {pathways.map((item) => <option key={item.pathway_code} value={item.pathway_code}>{item.pathway_name.split('—')[0].trim()}</option>)}
                  </select>
                  <small className="field-hint">Choose the pathway that applies to your academic registration.</small>
                </label>
              )}
            </div>
            {semesterRecord && pathways.length > 1 && (
              <div className="pathway-explainer"><AlertCircle size={16} /><span>{pathways.find((item) => item.pathway_code === pathway)?.pathway_name || 'Scheme A and Scheme B have different final-year structures. Select the one applicable to you.'}</span></div>
            )}
            <div className="form-footer">
              <span><span className="secure-dot" /> Local profile preview · Account profiles save to database</span>
              <button className="button button-primary" type="submit" disabled={saving || !semester || !pathway}>
                {saving ? <><LoaderCircle className="spin" size={16} /> Saving</> : <>Save college profile <ArrowRight size={15} /></>}
              </button>
            </div>
          </form>
        </section>
      )}

      <div className="coverage-note">
        <CheckCircle2 size={16} />
        <span>Without signing in, this profile remains local to this browser. Parent-managed learner profiles are stored in the account database.</span>
      </div>
    </>
  );
}
