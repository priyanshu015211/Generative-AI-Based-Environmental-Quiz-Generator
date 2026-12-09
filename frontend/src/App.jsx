import { useEffect, useMemo, useState } from 'react';
import { ArrowLeft, ChevronRight, House, Menu, X } from 'lucide-react';
import { api } from './api.js';
import Sidebar from './components/Sidebar.jsx';
import ApiUnavailable from './components/ApiUnavailable.jsx';
import Overview from './pages/Overview.jsx';
import CurriculumView from './pages/CurriculumView.jsx';
import QuizStudio from './pages/QuizStudio.jsx';
import QuestionBank from './pages/QuestionBank.jsx';
import Performance from './pages/Performance.jsx';

const PROFILE_STORAGE_KEY = 'ecoquiz.student-profile.v1';
const PAGE_LABELS = { overview: 'Overview', curriculum: 'Academic profile', 'school-curriculum': 'School curriculum', 'college-curriculum': 'College curriculum', 'question-bank': 'Question bank', quiz: 'Quiz studio', performance: 'Performance' };

function getOrCreateLearnerId(scope = 'general') {
  const safeScope = String(scope || 'general').replace(/[^A-Za-z0-9._-]/g, '-').slice(0, 36) || 'general';
  const storageKey = `ecoquiz.learner-id.v2.${safeScope}`;
  try {
    const existing = localStorage.getItem(storageKey);
    if (existing && /^[A-Za-z0-9._:-]{3,80}$/.test(existing)) return existing;
    const generated = globalThis.crypto?.randomUUID?.() || `browser-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
    localStorage.setItem(storageKey, generated);
    return generated;
  } catch {
    return `anonymous-${safeScope}`.slice(0, 80);
  }
}

function readSavedProfile() {
  try {
    const value = localStorage.getItem(PROFILE_STORAGE_KEY);
    return value ? JSON.parse(value) : null;
  } catch {
    return null;
  }
}

function App() {
  const [view, setView] = useState('overview');
  const [viewHistory, setViewHistory] = useState([]);
  const [profileDraftSystem, setProfileDraftSystem] = useState(() => readSavedProfile()?.education_system || 'UNIVERSITY');
  const [profile, setProfile] = useState(readSavedProfile);
  const learnerScope = profile?.curriculum_code || profile?.program_code || 'general';
  const learnerId = useMemo(() => getOrCreateLearnerId(learnerScope), [learnerScope]);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [curriculum, setCurriculum] = useState(null);
  const [educationOptions, setEducationOptions] = useState(null);
  const [quizOptions, setQuizOptions] = useState(null);
  const [questionBankOptions, setQuestionBankOptions] = useState(null);
  const [profileCourses, setProfileCourses] = useState([]);
  const [apiReady, setApiReady] = useState(false);
  const [loading, setLoading] = useState(true);
  const [globalError, setGlobalError] = useState('');

  useEffect(() => {
    let active = true;
    async function initialise() {
      try {
        const [catalogue, options, questionBank, education] = await Promise.all([
          api.curriculum(), api.quizOptions(), api.curriculumQuestionBankOptions(), api.educationOptions(),
        ]);
        if (!active) return;
        setCurriculum(catalogue);
        setEducationOptions(education);
        setQuizOptions(options);
        setQuestionBankOptions(questionBank);
        setApiReady(true);
        const saved = readSavedProfile();
        if (saved?.semester && saved?.pathway_code) {
          try {
            const courseResult = await api.courses(saved.semester, saved.pathway_code);
            if (active) setProfileCourses(courseResult.courses || []);
          } catch {
            if (active) setProfileCourses([]);
          }
        }
      } catch (error) {
        if (active) setGlobalError(error.message || 'Could not connect to the EcoQuiz API.');
      } finally {
        if (active) setLoading(false);
      }
    }
    initialise();
    return () => { active = false; };
  }, []);

  function changeView(nextView, options = {}) {
    if (options.educationSystem) setProfileDraftSystem(options.educationSystem);
    if (nextView !== view) setViewHistory((history) => [...history, view]);
    setView(nextView);
    setMobileNavOpen(false);
    setGlobalError('');
  }

  function goBack() {
    const previousView = viewHistory.length ? viewHistory[viewHistory.length - 1] : 'overview';
    setViewHistory((history) => history.slice(0, -1));
    setView(previousView);
    setMobileNavOpen(false);
    setGlobalError('');
  }

  function goHome() {
    setViewHistory([]);
    setView('overview');
    setMobileNavOpen(false);
    setGlobalError('');
  }

  function handleProfileSaved(nextProfile, courses) {
    setProfile(nextProfile);
    setProfileDraftSystem(nextProfile?.education_system || 'UNIVERSITY');
    setProfileCourses(courses || []);
    let storageWarning = '';
    try {
      localStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify(nextProfile));
    } catch {
      storageWarning = 'The profile is active for this session, but browser storage is unavailable. Keep this tab open to retain it.';
    }
    const destination = nextProfile?.education_system === 'SCHOOL' ? 'school-curriculum' : 'college-curriculum';
    if (destination !== view) setViewHistory((history) => [...history, view]);
    setView(destination);
    setGlobalError(storageWarning);
  }

  function clearProfile() {
    try { localStorage.removeItem(PROFILE_STORAGE_KEY); } catch { /* Browser storage may be disabled. */ }
    setProfile(null);
    setProfileCourses([]);
    setProfileDraftSystem(profile?.education_system || 'UNIVERSITY');
    if (view !== 'curriculum') setViewHistory((history) => [...history, view]);
    setView('curriculum');
  }

  const pageTitle = PAGE_LABELS[view] || 'Overview';

  return (
    <div className="app-shell">
      <Sidebar
        view={view}
        mobileNavOpen={mobileNavOpen}
        onViewChange={changeView}
        onClose={() => setMobileNavOpen(false)}
        profile={profile}
        apiReady={apiReady}
        loading={loading}
      />

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button className="icon-button mobile-menu" onClick={() => setMobileNavOpen(true)} aria-label="Open navigation"><Menu size={20} /></button>
            <div className="breadcrumbs"><span>EcoQuiz AI</span><ChevronRight size={14} /><strong>{pageTitle}</strong></div>
            <div className="topbar-page-actions">
              <button className="topbar-action" type="button" onClick={goBack} aria-label="Go to previous page"><ArrowLeft size={15} /><span>Back</span></button>
              <button className="topbar-action topbar-home-action" type="button" onClick={goHome} aria-label="Go to home page"><House size={15} /><span>Home</span></button>
            </div>
          </div>
          <div className="topbar-right">
            <span className="build-tag"><span className="build-dot" /> DEVELOPMENT PREVIEW</span>
            <div className="avatar-chip">{profile?.student_name ? profile.student_name.trim().slice(0, 1).toUpperCase() : 'S'}</div>
          </div>
        </header>

        <div className="page-content">
          {globalError && <div className="alert alert-error"><span>{globalError}</span><button onClick={() => setGlobalError('')} aria-label="Dismiss error"><X size={15} /></button></div>}
          {loading ? (
            <div className="loading-screen"><span className="loading-spinner" /><span>Preparing your learning space…</span></div>
          ) : !apiReady ? (
            <ApiUnavailable onRetry={() => window.location.reload()} />
          ) : view === 'overview' ? (
            <Overview profile={profile} profileCourses={profileCourses} curriculum={curriculum} quizOptions={quizOptions} onNavigate={changeView} />
          ) : ['curriculum', 'school-curriculum', 'college-curriculum'].includes(view) ? (
            <CurriculumView section={view} curriculum={curriculum} educationOptions={educationOptions} profile={profile} onProfileSaved={handleProfileSaved} onClearProfile={clearProfile} onNavigate={changeView} initialEducationSystem={profileDraftSystem} />
          ) : view === 'question-bank' ? (
            <QuestionBank options={questionBankOptions} profile={profile} learnerId={learnerId} onNavigate={changeView} />
          ) : view === 'performance' ? (
            <Performance learnerId={learnerId} profile={profile} onNavigate={changeView} />
          ) : (
            <QuizStudio options={quizOptions} learnerId={learnerId} profile={profile} onNavigate={changeView} />
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
