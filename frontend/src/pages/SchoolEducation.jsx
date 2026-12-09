import { useEffect, useMemo, useState } from 'react';
import { AlertCircle, ArrowRight, BadgeCheck, BookOpen, BookText, CheckCircle2, ExternalLink, GraduationCap, Layers3, LoaderCircle, School, ShieldCheck, X } from 'lucide-react';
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
      setNotice(response.coverage?.status === 'EVS_AVAILABLE'
        ? `School profile saved. An EVS-only topic catalogue with ${response.coverage.topic_count} topic areas and ${response.coverage.question_count} draft questions is available.`
        : 'School profile saved. An EVS question bank is not yet imported for this exact board, class, session and medium.');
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
  const [catalogue, setCatalogue] = useState(null);
  const [selectedSubjectCode, setSelectedSubjectCode] = useState('');
  const [loadingCatalogue, setLoadingCatalogue] = useState(true);
  const [catalogueError, setCatalogueError] = useState('');

  useEffect(() => {
    let active = true;
    setLoadingCatalogue(true);
    setCatalogue(null);
    setCatalogueError('');
    api.schoolCurriculum({
      boardCode: profile.board_code,
      gradeCode: profile.grade_code,
      academicSession: profile.academic_session,
      medium: profile.medium_of_instruction,
    })
      .then((data) => {
        if (!active) return;
        setCatalogue(data);
        setSelectedSubjectCode(data.subjects?.[0]?.subject_code || '');
      })
      .catch((loadError) => {
        if (active) setCatalogueError(loadError.message || 'No matching school curriculum catalogue is available.');
      })
      .finally(() => { if (active) setLoadingCatalogue(false); });
    return () => { active = false; };
  }, [profile.board_code, profile.grade_code, profile.academic_session, profile.medium_of_instruction]);

  const selectedSubject = catalogue?.subjects?.find((subject) => subject.subject_code === selectedSubjectCode)
    || catalogue?.subjects?.[0]
    || null;
  const chapterCount = (catalogue?.subjects || []).reduce((total, subject) => total + (subject.chapters?.length || 0), 0);

  return (
    <section className="panel school-profile-preview">
      <div className="panel-heading">
        <div><div className="eyebrow">SCHOOL LEARNING PATH / PROFILE</div><h3>{profile.board_short_name} · {profile.level_label}</h3></div>
        <span className={`syllabus-status ${catalogue ? 'available' : 'review'}`}>{catalogue ? 'Partial catalogue' : 'Catalogue status'}</span>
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

      {loadingCatalogue && (
        <div className="school-catalogue-loading"><LoaderCircle className="spin" size={18} /> Loading the matching school curriculum reference catalogue…</div>
      )}

      {!loadingCatalogue && !catalogue && (
        <div className="school-curriculum-status">
          <BookOpen size={19} />
          <div><strong>Curriculum catalogue not imported for this selection.</strong><p>{catalogueError || 'The current school pilot covers CBSE Class 6, 2026–27, English medium. Other board, class, session and medium combinations will be added after source verification.'}</p></div>
        </div>
      )}

      {catalogue && (
        <>
          <div className="school-catalogue-stats">
            <div><strong>{catalogue.subjects?.length || 0}</strong><span>Subject records</span></div>
            <div><strong>{chapterCount}</strong><span>Chapter / unit records</span></div>
            <div><strong>{catalogue.cross_curricular_frameworks?.length || 0}</strong><span>Cross-curricular frameworks</span></div>
          </div>
          <div className="school-curriculum-status school-curriculum-status-success">
            <BadgeCheck size={19} />
            <div><strong>Partial source-linked catalogue loaded</strong><p>{catalogue.curriculum?.scope_note} Chapter/activity lists shown below reflect only the records imported from the cited NCERT/CIET references.</p></div>
          </div>

          <div className="school-subject-explorer">
            <div className="school-subject-picker">
              <div className="eyebrow">SUBJECTS / TEXTBOOKS</div>
              {catalogue.subjects.map((subject) => (
                <button
                  type="button"
                  key={subject.subject_code}
                  className={`school-subject-option ${selectedSubject?.subject_code === subject.subject_code ? 'selected' : ''}`}
                  onClick={() => setSelectedSubjectCode(subject.subject_code)}
                  aria-pressed={selectedSubject?.subject_code === subject.subject_code}
                >
                  <span><strong>{subject.subject_name}</strong><small>{subject.textbook_title}</small></span>
                  <em>{subject.chapters?.length ? `${subject.chapters.length} units` : 'Reference'}</em>
                </button>
              ))}
            </div>

            {selectedSubject && (
              <div className="school-subject-detail">
                <div className="school-subject-title">
                  <div className="eyebrow">{selectedSubject.subject_category?.replaceAll('_', ' ') || 'SUBJECT'}</div>
                  <h4>{selectedSubject.subject_name}</h4>
                  <p>Textbook: <strong>{selectedSubject.textbook_title}</strong></p>
                  <span className={`syllabus-status ${selectedSubject.chapters?.length ? 'available' : 'review'}`}>
                    {selectedSubject.chapters?.length ? selectedSubject.record_status.replaceAll('_', ' ').toLowerCase() : 'Textbook reference only'}
                  </span>
                </div>
                {selectedSubject.chapters?.length > 0 ? (
                  <div className="school-chapter-list">
                    {selectedSubject.chapters.map((chapter) => (
                      <details className="school-chapter-item" key={`${selectedSubject.subject_code}-${chapter.chapter_number}`}>
                        <summary>
                          <span className="module-number">{String(chapter.chapter_number).padStart(2, '0')}</span>
                          <span><strong>{chapter.chapter_title}</strong><small>{chapter.learning_activity_references?.length || 0} CIET activity references</small></span>
                        </summary>
                        {chapter.learning_activity_references?.length > 0 ? (
                          <ul>{chapter.learning_activity_references.map((activity, index) => <li key={`${activity.title_as_listed}-${index}`}>{activity.title_as_listed}</li>)}</ul>
                        ) : (
                          <p className="school-chapter-note">{chapter.activity_index_note || 'No detailed activity references have been imported for this chapter.'}</p>
                        )}
                      </details>
                    ))}
                  </div>
                ) : (
                  <div className="school-chapter-note">The official Grade 6 textbook is referenced, but chapter-level content has not yet been imported or reviewed for this subject.</div>
                )}
                {(selectedSubject.supplementary_learning_activity_references || []).length > 0 && (
                  <div className="school-supplementary-activities">
                    <strong>Supplementary grammar and composition activities</strong>
                    <ul>{selectedSubject.supplementary_learning_activity_references.map((activity) => <li key={activity.title_as_listed}>{activity.title_as_listed}</li>)}</ul>
                  </div>
                )}
                {(selectedSubject.notes || []).map((note) => <p className="school-catalogue-note" key={note}>{note}</p>)}
              </div>
            )}
          </div>

          <div className="school-language-policy">
            <div className="school-framework-heading"><BookText size={17} /><strong>Language textbook references and school selection</strong></div>
            <div className="school-language-books">
              {(catalogue.language_textbook_references || []).map((item) => (
                <span key={item.language_name}><strong>{item.language_name}</strong><small>{item.textbook_title}</small></span>
              ))}
            </div>
            <p>{catalogue.language_policy?.note}</p>
          </div>

          {(catalogue.cross_curricular_frameworks || []).map((framework) => (
            <div className="school-framework-card" key={framework.framework_code}>
              <div className="school-framework-heading"><Layers3 size={17} /><strong>{framework.framework_name}</strong><span>Cross-curricular</span></div>
              <p>{framework.integration_note}</p>
              <div className="school-framework-components">
                {framework.components.map((component) => (
                  <div key={component.component_name}>
                    <strong>{component.component_name}</strong>
                    <span>{component.annual_hours == null ? 'Hours not separately specified' : `${component.annual_hours} hours / year`}</span>
                    {component.learning_outcomes?.length > 0 && <ul>{component.learning_outcomes.map((outcome) => <li key={outcome}>{outcome}</li>)}</ul>}
                  </div>
                ))}
              </div>
            </div>
          ))}

          <div className="school-curriculum-status school-curriculum-status-warning">
            <BookOpen size={18} />
            <div><strong>School question bank not imported</strong><p>These subject and chapter records are not yet connected to quizzes. CBSE Class 6 questions will be added only after they are mapped to this catalogue and reviewed separately.</p></div>
          </div>
          <div className="school-source-links school-catalogue-sources">
            <span>Source references:</span>
            {(catalogue.sources || []).map((source) => <a key={source.source_id} href={source.source_url} target="_blank" rel="noreferrer">{source.source_title} <ExternalLink size={11} /></a>)}
          </div>
          {(catalogue.catalogue_warnings || []).map((warning) => <p className="school-catalogue-warning" key={warning}>{warning}</p>)}
        </>
      )}

      <div className="school-source-links">
        <span>Board profile reference pages:</span>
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
