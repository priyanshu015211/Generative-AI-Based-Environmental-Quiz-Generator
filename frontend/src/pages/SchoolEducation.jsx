import { useEffect, useMemo, useState } from 'react';
import { AlertCircle, ArrowRight, BookOpen, CheckCircle2, GraduationCap, LoaderCircle, School, ShieldCheck, X } from 'lucide-react';
import { api } from '../api.js';

const STREAM_LABELS = {
  SCIENCE: 'Science',
  COMMERCE: 'Commerce',
  HUMANITIES: 'Humanities / Arts',
  VOCATIONAL: 'Vocational',
  NOT_SPECIFIED: 'Not specified',
};

export function SchoolProfileForm({ educationOptions, profile, onSaved }) {
  const schoolOptions = educationOptions?.school;
  const boards = schoolOptions?.boards || [];
  const [boardCode, setBoardCode] = useState(profile?.board_code || boards[0]?.board_code || 'CBSE');
  const selectedBoard = useMemo(
    () => boards.find((board) => board.board_code === boardCode) || boards[0],
    [boards, boardCode],
  );
  const [gradeCode, setGradeCode] = useState(profile?.grade_code || selectedBoard?.levels?.find((level) => level.grade_number === 6)?.grade_code || selectedBoard?.levels?.[0]?.grade_code || 'CLASS_6');
  const selectedLevel = selectedBoard?.levels?.find((level) => level.grade_code === gradeCode);
  const [studentName, setStudentName] = useState(profile?.student_name || '');
  const [institutionName, setInstitutionName] = useState(profile?.institution_name || '');
  const [academicSession, setAcademicSession] = useState(profile?.academic_session || schoolOptions?.default_academic_session || '2026-27');
  const [medium, setMedium] = useState(profile?.medium_of_instruction || 'English');
  const [stream, setStream] = useState(profile?.study_stream || '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    if (!selectedBoard?.levels?.some((level) => level.grade_code === gradeCode)) {
      setGradeCode(selectedBoard?.levels?.[0]?.grade_code || '');
    }
  }, [selectedBoard, gradeCode]);

  useEffect(() => {
    if ((selectedLevel?.grade_number || 0) < 11) setStream('');
  }, [selectedLevel?.grade_number]);

  async function handleSubmit(event) {
    event.preventDefault();
    setError('');
    setNotice('');
    setSaving(true);
    try {
      const response = await api.saveSchoolProfile({
        board_code: boardCode,
        grade_code: gradeCode,
        academic_session: academicSession.trim(),
        medium_of_instruction: medium.trim(),
        study_stream: stream || null,
        student_name: studentName.trim(),
        institution_name: institutionName.trim(),
      });
      onSaved(response.profile);
      setNotice('School profile saved in this browser. Subject and chapter data will appear after verified curriculum import.');
    } catch (saveError) {
      setError(saveError.message || 'Could not save the school profile.');
    } finally {
      setSaving(false);
    }
  }

  if (!selectedBoard) {
    return <div className="empty-state"><h3>School board options unavailable</h3><p>The local school board catalogue could not be loaded.</p></div>;
  }

  return (
    <section className="panel profile-form-panel school-profile-form-panel">
      <div className="panel-heading">
        <div><div className="eyebrow">SCHOOL EDUCATION / STUDENT SETUP</div><h3>Build your school learning profile</h3></div>
        <span className="panel-index">JSON-BASED · NO ACCOUNT</span>
      </div>
      <p className="panel-copy">Select your board and current class. We keep school curricula separate because subject lists and learning plans differ by board and academic year.</p>

      {notice && <div className="alert alert-success"><CheckCircle2 size={16} />{notice}<button type="button" onClick={() => setNotice('')} aria-label="Dismiss notice"><X size={14} /></button></div>}
      {error && <div className="alert alert-error"><AlertCircle size={16} />{error}<button type="button" onClick={() => setError('')} aria-label="Dismiss error"><X size={14} /></button></div>}

      <form onSubmit={handleSubmit}>
        <div className="school-board-grid">
          {boards.map((board) => (
            <button
              type="button"
              key={board.board_code}
              className={`school-board-choice ${boardCode === board.board_code ? 'selected' : ''}`}
              onClick={() => { setBoardCode(board.board_code); setGradeCode(board.levels?.find((level) => level.grade_number === 6)?.grade_code || board.levels?.[0]?.grade_code || ''); }}
              aria-pressed={boardCode === board.board_code}
            >
              <span className="school-board-icon"><School size={19} /></span>
              <strong>{board.short_name}</strong>
              <small>{board.board_code === 'CISCE' ? 'ICSE / ISC' : board.board_code === 'KARNATAKA_STATE' ? 'State curriculum + PUC' : 'Classes 1–12'}</small>
            </button>
          ))}
        </div>

        <div className="form-grid school-form-grid">
          <label className="field">
            <span>Current class / level</span>
            <select value={gradeCode} onChange={(event) => setGradeCode(event.target.value)} required>
              {selectedBoard.levels.map((level) => <option key={level.grade_code} value={level.grade_code}>{level.level_label}</option>)}
            </select>
            {selectedLevel && <small className="field-hint">{selectedLevel.stage_label}</small>}
          </label>
          <label className="field">
            <span>Academic session</span>
            <input value={academicSession} onChange={(event) => setAcademicSession(event.target.value)} placeholder="2026-27" minLength={7} maxLength={7} required />
          </label>
          <label className="field">
            <span>Medium of instruction</span>
            <input value={medium} onChange={(event) => setMedium(event.target.value)} placeholder="e.g. English, Kannada, Hindi" maxLength={60} required />
          </label>
          {(selectedLevel?.grade_number || 0) >= 11 && (
            <label className="field">
              <span>Study stream <small>OPTIONAL</small></span>
              <select value={stream} onChange={(event) => setStream(event.target.value)}>
                <option value="">Select if applicable</option>
                {(schoolOptions.stream_options || []).map((item) => <option key={item.code} value={item.code}>{item.label}</option>)}
              </select>
              <small className="field-hint">This is a broad stream label, not a subject combination.</small>
            </label>
          )}
          <label className="field">
            <span>Student name <small>OPTIONAL</small></span>
            <input value={studentName} onChange={(event) => setStudentName(event.target.value)} placeholder="Enter name" maxLength={100} />
          </label>
          <label className="field">
            <span>School name <small>OPTIONAL</small></span>
            <input value={institutionName} onChange={(event) => setInstitutionName(event.target.value)} placeholder="Enter school name" maxLength={180} />
          </label>
        </div>

        <div className="school-source-note"><ShieldCheck size={16} /><div><strong>{selectedBoard.board_name}</strong><span>{selectedBoard.source_note}</span></div></div>
        <div className="form-footer">
          <span><span className="secure-dot" /> Saved locally in this browser · No student account</span>
          <button className="button button-primary" type="submit" disabled={saving || !gradeCode || !academicSession.trim() || !medium.trim()}>
            {saving ? <><LoaderCircle className="spin" size={16} /> Saving</> : <>Save school profile <ArrowRight size={15} /></>}
          </button>
        </div>
      </form>
    </section>
  );
}

export function SchoolProfilePreview({ profile, onEdit, onClearProfile }) {
  return (
    <section className="panel school-profile-preview">
      <div className="panel-heading">
        <div><div className="eyebrow">SCHOOL LEARNING PATH / PROFILE</div><h3>{profile.board_short_name} · {profile.level_label}</h3></div>
        <span className="syllabus-status review">Subject catalogue pending</span>
      </div>
      <div className="school-profile-identity">
        <div className="school-profile-icon"><School size={25} /></div>
        <div><strong>{profile.student_name || 'Student profile'}</strong><span>{profile.board_name}</span></div>
      </div>
      <div className="school-profile-details">
        <div><span>CLASS / LEVEL</span><strong>{profile.level_label}</strong></div>
        <div><span>PATHWAY</span><strong>{profile.stage_label}</strong></div>
        <div><span>ACADEMIC SESSION</span><strong>{profile.academic_session}</strong></div>
        <div><span>MEDIUM</span><strong>{profile.medium_of_instruction}</strong></div>
        {profile.study_stream_label && <div><span>STREAM</span><strong>{profile.study_stream_label}</strong></div>}
        {profile.institution_name && <div><span>SCHOOL</span><strong>{profile.institution_name}</strong></div>}
      </div>
      <div className="school-curriculum-status">
        <BookOpen size={19} />
        <div><strong>School profile is active. Subject catalogue is not imported yet.</strong><p>Board-specific subjects, chapters, concepts and question banks will be enabled after the official class-wise curriculum is reviewed and added. The VTU course bank will not be shown as school content.</p></div>
      </div>
      <div className="school-source-links">
        <span>Official reference pages:</span>
        {(profile.source_urls || []).map((url) => <a key={url} href={url} target="_blank" rel="noreferrer">{new URL(url).hostname.replace(/^www\./, '')}</a>)}
      </div>
      <div className="form-footer">
        <span><span className="secure-dot" /> Profile stored in browser local storage</span>
        <div className="school-profile-actions">
          <button type="button" className="text-button danger-text" onClick={onClearProfile}>Clear profile</button>
          <button type="button" className="button button-primary" onClick={onEdit}>Edit school profile</button>
        </div>
      </div>
    </section>
  );
}
