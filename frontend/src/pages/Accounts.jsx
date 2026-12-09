import { useEffect, useRef, useState } from 'react';
import { api } from '../api.js';
import { ShieldCheck, Users, School, GraduationCap, LogIn, UserPlus, LogOut, Plus, Copy, CheckCircle2, AlertTriangle, Eye, Trash2 } from 'lucide-react';

const SCHOOL_BOARDS = [
  { value: 'CBSE', label: 'CBSE' },
  { value: 'CISCE', label: 'CISCE (ICSE / ISC)' },
  { value: 'KARNATAKA_STATE', label: 'Karnataka State Board' },
];
const GRADE_OPTIONS = [
  ...Array.from({ length: 12 }, (_, index) => ({ value: `CLASS_${index + 1}`, label: `Class ${index + 1}` })),
  { value: 'PUC_I', label: 'PUC I' },
  { value: 'PUC_II', label: 'PUC II' },
];

export default function Accounts({ account, onAccountChanged, onNavigate, tokenAction, onTokenActionConsumed }) {
  const [mode, setMode] = useState('login');
  const [role, setRole] = useState('PARENT');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [profileSystem, setProfileSystem] = useState('SCHOOL');
  const [childName, setChildName] = useState('');
  const [boardCode, setBoardCode] = useState('CBSE');
  const [gradeCode, setGradeCode] = useState('CLASS_6');
  const [academicSession, setAcademicSession] = useState('2026-27');
  const [medium, setMedium] = useState('English');
  const [schemeCode, setSchemeCode] = useState('2022');
  const [semester, setSemester] = useState('5');
  const [pathway, setPathway] = useState('COMMON');
  const [developmentAttestation, setDevelopmentAttestation] = useState(false);
  const [children, setChildren] = useState([]);
  const [sharedAccess, setSharedAccess] = useState({});
  const [inviteCode, setInviteCode] = useState('');
  const [shareChildId, setShareChildId] = useState('');
  const [className, setClassName] = useState('EVS Learning Group');
  const [schoolName, setSchoolName] = useState('');
  const [classrooms, setClassrooms] = useState([]);
  const [selectedClassroom, setSelectedClassroom] = useState('');
  const [roster, setRoster] = useState([]);
  const [selectedProgress, setSelectedProgress] = useState(null);
  const [reviewQueue, setReviewQueue] = useState([]);
  const [newInviteCode, setNewInviteCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [canResendVerification, setCanResendVerification] = useState(false);
  const handledTokenRef = useRef('');

  async function refreshAccount() {
    const data = await api.authMe();
    if (data.authenticated && data.user?.role === 'PARENT') {
      setChildren(data.children || []);
      const accessRows = {};
      await Promise.all((data.children || []).map(async (child) => {
        try { accessRows[child.id] = (await api.listEducatorAccess(child.id)).access || []; } catch { accessRows[child.id] = []; }
      }));
      setSharedAccess(accessRows);
    } else { setChildren([]); setSharedAccess({}); }
    if (data.authenticated && data.user?.role === 'EDUCATOR') setClassrooms(data.classrooms || []);
    else setClassrooms([]);
    onAccountChanged?.(data);
    return data;
  }

  useEffect(() => {
    refreshAccount().catch(() => {});
    // This page refreshes the session summary when mounted; account changes are callback-driven.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!tokenAction?.token || handledTokenRef.current === tokenAction.token) return;
    handledTokenRef.current = tokenAction.token;
    if (tokenAction.type === 'reset-password') {
      setMode('reset');
      setResetToken(tokenAction.token);
      setNotice('Choose a new password. Your old sessions will be signed out.');
      onTokenActionConsumed?.();
      return;
    }
    if (tokenAction.type === 'verify-email') {
      setBusy(true); setError('');
      api.authVerifyEmail({ token: tokenAction.token })
        .then((result) => { setNotice(result.message || 'Email verified. You can sign in.'); setMode('login'); setCanResendVerification(false); })
        .catch((requestError) => { setError(requestError.message || 'This verification link is invalid or expired.'); setCanResendVerification(true); })
        .finally(() => { setBusy(false); onTokenActionConsumed?.(); });
    }
  }, [tokenAction, onTokenActionConsumed]);

  async function handleAuthSubmit(event) {
    event.preventDefault(); setBusy(true); setError(''); setNotice('');
    try {
      if (mode === 'forgot') {
        const result = await api.authRequestPasswordReset({ email });
        setNotice(result.message || 'Check your email for a password-reset link.');
        setMode('login');
        return;
      }
      if (mode === 'reset') {
        if (newPassword !== confirmPassword) throw new Error('The passwords do not match.');
        const result = await api.authConfirmPasswordReset({ token: resetToken, new_password: newPassword });
        setNotice(result.message || 'Password updated. Sign in again.');
        setMode('login'); setResetToken(''); setNewPassword(''); setConfirmPassword('');
        return;
      }
      if (mode === 'register') {
        const result = await api.authRegister({ email, password, display_name: displayName, role });
        if (result.requires_email_verification) {
          setNotice(result.message || 'Check your email to verify your account before signing in.');
          setCanResendVerification(true);
          setMode('login'); setPassword('');
          return;
        }
      }
      await api.authLogin({ email, password });
      await refreshAccount();
      setNotice(mode === 'register' ? 'Account created and signed in.' : 'Signed in successfully.');
      setPassword(''); setCanResendVerification(false);
    } catch (requestError) {
      setError(requestError.message || 'Could not authenticate this account.');
      if (mode === 'login' && /verification required/i.test(requestError.message || '')) setCanResendVerification(true);
    }
    finally { setBusy(false); }
  }

  async function resendVerification() {
    setBusy(true); setError(''); setNotice('');
    try {
      const result = await api.authResendVerification({ email });
      setNotice(result.message || 'If the account needs verification, a link has been sent.');
    } catch (requestError) { setError(requestError.message || 'Could not send the verification email.'); }
    finally { setBusy(false); }
  }

  async function handleLogout() {
    setBusy(true); setError('');
    try { await api.authLogout(); setChildren([]); setClassrooms([]); setRoster([]); setSelectedProgress(null); await refreshAccount(); setNotice('Signed out.'); }
    catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  async function handleCreateChild(event) {
    event.preventDefault(); setBusy(true); setError(''); setNotice('');
    try {
      let profile;
      if (profileSystem === 'SCHOOL') {
        profile = { board_code: boardCode, grade_code: gradeCode, academic_session: academicSession,
          medium_of_instruction: medium, student_name: childName, institution_name: schoolName };
      } else {
        profile = { scheme_code: schemeCode, semester: Number(semester), pathway_code: pathway,
          student_name: childName, institution_name: schoolName };
      }
      const result = await api.createManagedChild({ display_name: childName, education_system: profileSystem,
        profile, development_attestation: developmentAttestation });
      await refreshAccount();
      setChildName(''); setDevelopmentAttestation(false);
      setNotice(`Learner profile created. ${result.notice || ''}`);
    } catch (requestError) { setError(requestError.message || 'Could not create the learner profile.'); }
    finally { setBusy(false); }
  }

  async function handleSelectChild(childId) {
    setBusy(true); setError(''); setNotice('');
    try { await api.selectManagedChild(childId); await refreshAccount(); setNotice('Learner selected. Their EVS activity will now be saved to this account.'); }
    catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  async function handleDeleteChild(childId) {
    if (!window.confirm('Delete this learner profile and its saved quiz history? This cannot be undone.')) return;
    setBusy(true); setError('');
    try { await api.deleteManagedChild(childId); await refreshAccount(); setNotice('Learner profile and stored quiz history deleted.'); }
    catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  async function handleRevokeAccess(childId, accessId) {
    setBusy(true); setError('');
    try { await api.revokeEducatorAccess(childId, accessId); await refreshAccount(); setNotice('Educator access revoked.'); }
    catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  async function handleShareChild(event) {
    event.preventDefault(); setBusy(true); setError(''); setNotice('');
    try {
      const result = await api.grantEducatorAccess(shareChildId, { invite_code: inviteCode, consent_to_share: true });
      setInviteCode(''); await refreshAccount(); setNotice(`Access granted to ${result.access.class_name}.`);
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  async function handleCreateClassroom(event) {
    event.preventDefault(); setBusy(true); setError(''); setNotice(''); setNewInviteCode('');
    try {
      const result = await api.createClassroom({ class_name: className, school_name: schoolName });
      setNewInviteCode(result.invite_code); await refreshAccount();
      setNotice('Classroom created. Copy the invitation code; it is shown only once.');
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  async function loadRoster(classroomId) {
    setSelectedClassroom(classroomId); setSelectedProgress(null); setError('');
    try { const data = await api.educatorStudents(classroomId); setRoster(data.students || []); }
    catch (requestError) { setError(requestError.message); setRoster([]); }
  }

  async function loadProgress(studentId) {
    setSelectedProgress(null); setError('');
    try { const data = await api.educatorStudentProgress(studentId); setSelectedProgress(data); }
    catch (requestError) { setError(requestError.message); }
  }

  async function loadReviewQueue() {
    setError('');
    try { const data = await api.educatorReviewQueue(); setReviewQueue(data.drafts || []); }
    catch (requestError) { setError(requestError.message); }
  }

  async function decideQuestion(draftId, questionId, decision) {
    setBusy(true); setError('');
    try {
      await api.educatorReviewQuestion(draftId, questionId, { decision, reviewer_note: '' });
      await loadReviewQueue();
      setNotice(`Question ${decision.toLowerCase()}. It remains outside the active quiz bank.`);
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  if (!account?.authenticated) {
    return (
      <>
        <section className="page-heading-row"><div><div className="eyebrow">ACCOUNT AND FAMILY ACCESS</div><h1>Accounts & learning access</h1><p className="page-lede">Parents manage learner profiles; educators see progress only after a parent explicitly shares it.</p></div><div className="catalogue-seal"><ShieldCheck size={18}/><span>ROLE-BASED<br/>ACCESS</span></div></section>
        <section className="panel account-auth-panel">
          <div className="panel-heading"><div><div className="eyebrow">{mode === 'login' ? 'WELCOME BACK' : mode === 'register' ? 'CREATE AN ADULT ACCOUNT' : mode === 'forgot' ? 'ACCOUNT RECOVERY' : 'PASSWORD RESET'}</div><h3>{mode === 'login' ? 'Sign in to EcoQuiz AI' : mode === 'register' ? 'Register as a parent or educator' : mode === 'forgot' ? 'Request a password-reset link' : 'Choose a new password'}</h3></div><span className="panel-index">PARENT / EDUCATOR</span></div>
          <p className="panel-copy">Children do not create direct login accounts in this version. A parent or guardian creates and manages a learner profile.</p>
          <form onSubmit={handleAuthSubmit} className="account-form">
            {mode === 'register' && <><label className="field"><span>Your name</span><input value={displayName} onChange={(event) => setDisplayName(event.target.value)} required maxLength={100}/></label><label className="field"><span>Account type</span><select value={role} onChange={(event) => setRole(event.target.value)}><option value="PARENT">Parent / Guardian</option><option value="EDUCATOR">Educator</option></select></label></>}
            {mode !== 'reset' && <label className="field"><span>Email address</span><input type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required maxLength={254}/></label>}
            {(mode === 'login' || mode === 'register') && <label className="field"><span>Password {mode === 'register' && <small>MINIMUM 12 CHARACTERS</small>}</span><input type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} value={password} onChange={(event) => setPassword(event.target.value)} required minLength={mode === 'register' ? 12 : 1} maxLength={128}/></label>}
            {mode === 'reset' && <><label className="field"><span>New password <small>MINIMUM 12 CHARACTERS</small></span><input type="password" autoComplete="new-password" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} required minLength={12} maxLength={128}/></label><label className="field"><span>Confirm new password</span><input type="password" autoComplete="new-password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} required minLength={12} maxLength={128}/></label></>}
            <button className="button button-primary" type="submit" disabled={busy}>{busy ? 'Please wait…' : mode === 'login' ? <><LogIn size={15}/> Sign in</> : mode === 'register' ? <><UserPlus size={15}/> Create account</> : mode === 'forgot' ? 'Send reset link' : 'Update password'}</button>
          </form>
          {mode === 'login' && <div className="account-inline-actions"><button className="text-button" type="button" onClick={() => { setMode('forgot'); setError(''); setNotice(''); }}>Forgot password?</button>{canResendVerification && <button className="text-button" type="button" disabled={busy} onClick={resendVerification}>Resend verification email</button>}</div>}
          <button className="text-button account-mode-switch" type="button" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError(''); setNotice(''); }}>{mode === 'login' ? 'New here? Create a parent or educator account' : 'Back to sign in'}</button>
        </section>
        <div className="coverage-note"><AlertTriangle size={16}/><span>Development preview: local parent attestation is not verifiable parental consent. Do not use real children's personal information until the approved consent-verification flow and production privacy review are in place.</span></div>
        {error && <div className="alert alert-error">{error}</div>}{notice && <div className="alert alert-success">{notice}</div>}
      </>
    );
  }

  const isParent = account.user?.role === 'PARENT';
  const isEducator = account.user?.role === 'EDUCATOR';
  return (
    <>
      <section className="page-heading-row"><div><div className="eyebrow">SIGNED IN · {account.user?.role}</div><h1>Welcome, {account.user?.display_name}</h1><p className="page-lede">{isParent ? 'Manage child learner profiles and control who can view their EVS learning progress.' : 'Manage classrooms and view only the learner progress explicitly shared by parents.'}</p></div><button className="button button-quiet" type="button" onClick={handleLogout} disabled={busy}><LogOut size={15}/> Sign out</button></section>
      {isParent && <>
        <section className="panel account-section-panel">
          <div className="panel-heading"><div><div className="eyebrow">FAMILY LEARNERS</div><h3>Your learner profiles</h3></div><Users size={20}/></div>
          <div className="account-child-list">
            {children.length === 0 && <p className="muted-copy">No learner profiles yet. Create one below.</p>}
            {children.map((child) => <article className={`account-child-card ${account.active_student?.id === child.id ? 'active' : ''}`} key={child.id}><div><strong>{child.display_name}</strong><span>{child.profile?.level_label || child.profile?.semester_label || child.education_system} · {child.profile?.board_short_name || child.profile?.program_name || child.profile?.scheme_code || ''}</span><small>{child.consent_status}</small></div><div className="account-inline-actions"><button className="button button-primary" type="button" disabled={busy} onClick={() => handleSelectChild(child.id)}>Select learner</button><button className="icon-button danger-icon" type="button" title="Delete learner and quiz history" onClick={() => handleDeleteChild(child.id)}><Trash2 size={15}/></button></div></article>)}
          </div>
          {children.map((child) => (sharedAccess[child.id] || []).length > 0 && <div className="account-shared-access" key={`sharing-${child.id}`}><strong>{child.display_name} · Shared with</strong>{sharedAccess[child.id].map((access) => <div className="account-classroom-row" key={access.id}><div><strong>{access.educator_name}</strong><small>{access.class_name} · {access.school_name || 'Institution not specified'}</small></div><button className="button button-secondary" type="button" disabled={busy} onClick={() => handleRevokeAccess(child.id, access.id)}>Revoke access</button></div>)}</div>)}
        </section>
        <section className="panel account-section-panel">
          <div className="panel-heading"><div><div className="eyebrow">CREATE LEARNER</div><h3>Add a child profile</h3></div><Plus size={20}/></div>
          <form className="account-form" onSubmit={handleCreateChild}>
            <div className="form-grid">
              <label className="field"><span>Display name or nickname</span><input value={childName} onChange={(event) => setChildName(event.target.value)} required maxLength={80} placeholder="Avoid full legal name if not needed"/></label>
              <label className="field"><span>Education pathway</span><select value={profileSystem} onChange={(event) => setProfileSystem(event.target.value)}><option value="SCHOOL">School student</option><option value="UNIVERSITY">College student</option></select></label>
              {profileSystem === 'SCHOOL' ? <>
                <label className="field"><span>Board</span><select value={boardCode} onChange={(event) => setBoardCode(event.target.value)}>{SCHOOL_BOARDS.map((board) => <option key={board.value} value={board.value}>{board.label}</option>)}</select></label>
                <label className="field"><span>Class / level</span><select value={gradeCode} onChange={(event) => setGradeCode(event.target.value)}>{GRADE_OPTIONS.map((grade) => <option key={grade.value} value={grade.value}>{grade.label}</option>)}</select></label>
                <label className="field"><span>Academic session</span><input value={academicSession} onChange={(event) => setAcademicSession(event.target.value)} required pattern="\\d{4}-\\d{2}"/></label>
                <label className="field"><span>Medium</span><select value={medium} onChange={(event) => setMedium(event.target.value)}><option>English</option><option>Kannada</option><option>Hindi</option></select></label>
              </> : <>
                <label className="field"><span>VTU scheme</span><select value={schemeCode} onChange={(event) => { setSchemeCode(event.target.value); setSemester(event.target.value === '2022' ? '5' : '3'); setPathway('COMMON'); }}><option value="2022">2022 Scheme — BCS508 pilot</option><option value="2025">2025 Scheme — general college EVS</option></select></label>
                <label className="field"><span>Semester</span><select value={semester} onChange={(event) => setSemester(event.target.value)}>{(schemeCode === '2022' ? [5] : [3,4,5,6,7,8]).map((value) => <option key={value} value={String(value)}>Semester {value}</option>)}</select></label>
                {schemeCode === '2025' && Number(semester) >= 7 && <label className="field"><span>Pathway</span><select value={pathway} onChange={(event) => setPathway(event.target.value)}><option value="A">Scheme A</option><option value="B">Scheme B</option></select></label>}
              </>}
              <label className="field"><span>School / college name <small>OPTIONAL</small></span><input value={schoolName} onChange={(event) => setSchoolName(event.target.value)} maxLength={180}/></label>
            </div>
            <label className="account-consent-check"><input type="checkbox" checked={developmentAttestation} onChange={(event) => setDevelopmentAttestation(event.target.checked)} required/><span>I am the parent or lawful guardian and acknowledge this is a local development/test attestation, not legally verified parental consent.</span></label>
            <button className="button button-primary" type="submit" disabled={busy || !developmentAttestation}><Plus size={15}/> Create learner profile</button>
          </form>
        </section>
        {children.length > 0 && <section className="panel account-section-panel"><div className="panel-heading"><div><div className="eyebrow">SHARE PROGRESS</div><h3>Connect to an educator classroom</h3></div><ShieldCheck size={20}/></div><form className="account-form" onSubmit={handleShareChild}><div className="form-grid"><label className="field"><span>Learner</span><select value={shareChildId} onChange={(event) => setShareChildId(event.target.value)} required><option value="">Choose learner</option>{children.map((child) => <option value={child.id} key={child.id}>{child.display_name}</option>)}</select></label><label className="field"><span>Educator invitation code</span><input value={inviteCode} onChange={(event) => setInviteCode(event.target.value.toUpperCase())} required maxLength={20}/></label></div><label className="account-consent-check"><input type="checkbox" required/><span>I explicitly allow the educator who owns this invitation code to view this learner's profile and EVS learning progress. I can revoke access later.</span></label><button className="button button-secondary" type="submit" disabled={busy}>Grant educator access</button></form></section>}
      </>}
      {isEducator && <>
        <section className="panel account-section-panel"><div className="panel-heading"><div><div className="eyebrow">EDUCATOR WORKSPACE</div><h3>Create a classroom</h3></div><School size={20}/></div><form className="account-form" onSubmit={handleCreateClassroom}><div className="form-grid"><label className="field"><span>Classroom name</span><input value={className} onChange={(event) => setClassName(event.target.value)} maxLength={100} required/></label><label className="field"><span>School / institution</span><input value={schoolName} onChange={(event) => setSchoolName(event.target.value)} maxLength={180}/></label></div><button className="button button-primary" type="submit" disabled={busy}><Plus size={15}/> Create classroom</button></form>{newInviteCode && <div className="invite-code-box"><span>ONE-TIME DISPLAY INVITATION CODE</span><strong>{newInviteCode}</strong><button className="button button-secondary" type="button" onClick={() => navigator.clipboard?.writeText(newInviteCode)}><Copy size={14}/> Copy code</button><small>Share this with parents/guardians. They must grant learner access themselves.</small></div>}</section>
        <section className="panel account-section-panel"><div className="panel-heading"><div><div className="eyebrow">CLASSROOMS</div><h3>Your classrooms</h3></div><Users size={20}/></div>{classrooms.length === 0 ? <p className="muted-copy">No classrooms created yet.</p> : classrooms.map((classroom) => <div className="account-classroom-row" key={classroom.id}><div><strong>{classroom.class_name}</strong><small>{classroom.school_name || 'Institution not specified'} · Code ends {classroom.invite_code_hint}</small></div><button className="button button-secondary" type="button" onClick={() => loadRoster(classroom.id)}>View learners</button></div>)}</section>
        {selectedClassroom && <section className="panel account-section-panel"><div className="panel-heading"><div><div className="eyebrow">PARENT-SHARED ONLY</div><h3>Linked learners</h3></div><Users size={20}/></div>{roster.length === 0 ? <p className="muted-copy">No parents have shared learners with this classroom.</p> : roster.map((student) => <div className="account-classroom-row" key={student.id}><div><strong>{student.display_name}</strong><small>{student.profile?.level_label || student.profile?.semester_label || student.education_system}</small></div><button className="button button-secondary" type="button" onClick={() => loadProgress(student.id)}><Eye size={14}/> View progress</button></div>)}</section>}
        {selectedProgress && <section className="panel account-section-panel"><div className="eyebrow">SHARED LEARNING PROGRESS</div><h3>Quiz performance</h3><div className="account-metrics"><strong>{selectedProgress.performance?.overall?.accuracy_percent ?? 0}%<small>Accuracy</small></strong><strong>{selectedProgress.performance?.overall?.attempt_count ?? 0}<small>Quiz attempts</small></strong><strong>{selectedProgress.performance?.overall?.questions_answered ?? 0}<small>Questions</small></strong></div></section>}
        <section className="panel account-section-panel"><div className="panel-heading"><div><div className="eyebrow">CONTENT QUALITY</div><h3>AI question review</h3></div><button className="button button-secondary" type="button" onClick={loadReviewQueue}>Load review queue</button></div><p className="panel-copy">Review AI-generated EVS drafts. Approval does not automatically publish a question to the live quiz bank.</p>{reviewQueue.length === 0 ? <p className="muted-copy">The review queue is empty or has not been loaded.</p> : reviewQueue.map((draft) => <div className="educator-review-draft" key={draft.draft_id}><strong>{draft.topic?.topic_name || draft.topic?.topic || 'EVS topic'}</strong><small>{draft.questions?.length || 0} draft questions · {draft.status}</small>{(draft.questions || []).map((question) => <article className="educator-review-question" key={question.question_id}><p>{question.question}</p>{question.options && <ul>{question.options.map((option, index) => <li key={`${question.question_id}-${index}`}>{option}</li>)}</ul>}<small>Answer: {question.answer} · {question.difficulty} · {question.review_status}</small><div className="account-inline-actions"><button className="button button-secondary" type="button" disabled={busy || question.review_status !== 'PENDING_REVIEW'} onClick={() => decideQuestion(draft.draft_id, question.question_id, 'REJECTED')}>Reject</button><button className="button button-primary" type="button" disabled={busy || question.review_status !== 'PENDING_REVIEW'} onClick={() => decideQuestion(draft.draft_id, question.question_id, 'APPROVED')}>Approve draft</button></div></article>)}</div>)}</section>
      </>}
      {error && <div className="alert alert-error">{error}</div>}{notice && <div className="alert alert-success">{notice}</div>}
      <div className="coverage-note"><ShieldCheck size={16}/><span>Parent-controlled profiles and educator access grants are stored in the configured database. The learner identity is not exposed in URL parameters.</span></div>
    </>
  );
}
