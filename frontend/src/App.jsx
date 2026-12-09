import { useCallback, useEffect, useState } from 'react';
import { ArrowLeft, ChevronRight, House, Menu, X } from 'lucide-react';
import { api } from './api.js';
import Sidebar from './components/Sidebar.jsx';
import ApiUnavailable from './components/ApiUnavailable.jsx';
import Overview from './pages/Overview.jsx';
import CurriculumView from './pages/CurriculumView.jsx';
import QuizStudio from './pages/QuizStudio.jsx';
import QuestionBank from './pages/QuestionBank.jsx';
import Performance from './pages/Performance.jsx';
import AIQuestionGenerator from './pages/AIQuestionGenerator.jsx';
import EVSTutor from './pages/EVSTutor.jsx';
import LearningVideos from './pages/LearningVideos.jsx';
import LearningPath from './pages/LearningPath.jsx';
import Accounts from './pages/Accounts.jsx';

const PROFILE_STORAGE_KEY = 'ecoquiz.student-profile.v1';
const PAGE_LABELS = {
  overview: 'Overview', curriculum: 'Academic profile',
  'school-curriculum': 'School EVS', 'college-curriculum': 'College EVS',
  'question-bank': 'EVS question bank', quiz: 'EVS quiz studio', performance: 'Performance',
  accounts: 'Accounts & family', 'ai-generator': 'AI question generator', 'ai-tutor': 'EVS learning tutor',
  'learning-videos': 'EVS learning videos', 'learning-path': 'Personalised learning path',
};

function readSavedProfile() {
  try {
    const value = localStorage.getItem(PROFILE_STORAGE_KEY);
    return value ? JSON.parse(value) : null;
  } catch { return null; }
}

function clearLegacyLearnerIdentifiers() {
  try {
    const staleKeys = [];
    for (let index = 0; index < localStorage.length; index += 1) {
      const key = localStorage.key(index);
      if (key?.startsWith('ecoquiz.learner-id.v3.')) staleKeys.push(key);
    }
    staleKeys.forEach((key) => localStorage.removeItem(key));
  } catch {
    // Storage may be unavailable in privacy-restricted browser contexts.
  }
}

function App() {
  const [view, setView] = useState('overview');
  const [viewHistory, setViewHistory] = useState([]);
  const [profileDraftSystem, setProfileDraftSystem] = useState(() => readSavedProfile()?.education_system || 'UNIVERSITY');
  const [profile, setProfile] = useState(readSavedProfile);
  const [account, setAccount] = useState(null);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [curriculum, setCurriculum] = useState(null);
  const [educationOptions, setEducationOptions] = useState(null);
  const [evsOptions, setEvsOptions] = useState(null);
  const [evsOptionsLoading, setEvsOptionsLoading] = useState(false);
  const [evsOptionsError, setEvsOptionsError] = useState('');
  const [activeEvsTopicId, setActiveEvsTopicId] = useState('');
  const [activeDifficulty, setActiveDifficulty] = useState('');
  const [aiStatus, setAiStatus] = useState(null);
  const [apiReady, setApiReady] = useState(false);
  const [loading, setLoading] = useState(true);
  const [globalError, setGlobalError] = useState('');
  const [accountTokenAction, setAccountTokenAction] = useState(null);
  const clearAccountTokenAction = useCallback(() => setAccountTokenAction(null), []);

  useEffect(() => {
    const url = new URL(window.location.href);
    const hashParams = new URLSearchParams(url.hash.replace(/^#/, ''));
    const verificationToken = hashParams.get('verify_email');
    const resetToken = hashParams.get('reset_password');
    if (!verificationToken && !resetToken) return;
    hashParams.delete('verify_email');
    hashParams.delete('reset_password');
    window.history.replaceState(null, '', `${url.pathname}${url.search}`);
    setAccountTokenAction(verificationToken
      ? { type: 'verify-email', token: verificationToken }
      : { type: 'reset-password', token: resetToken });
    setView('accounts');
  }, []);

  useEffect(() => {
    clearLegacyLearnerIdentifiers();
    let active = true;
    async function initialise() {
      try {
        const [catalogue, education, ai] = await Promise.all([api.curriculum(), api.educationOptions(), api.aiStatus()]);
        if (!active) return;
        setCurriculum(catalogue);
        setEducationOptions(education);
        setAiStatus(ai);
        const accountState = await api.authMe().catch(() => null);
        if (!active) return;
        if (accountState?.authenticated) {
          setAccount(accountState);
          if (accountState.active_student?.profile) {
            setProfile(accountState.active_student.profile);
            try { localStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify(accountState.active_student.profile)); } catch { /* storage optional */ }
          } else {
            setProfile(null);
            try { localStorage.removeItem(PROFILE_STORAGE_KEY); } catch { /* storage optional */ }
          }
        } else {
          setAccount({ authenticated: false, user: null });
        }
        setApiReady(true);
      } catch (error) {
        if (active) setGlobalError(error.message || 'Could not connect to the EcoQuiz API.');
      } finally { if (active) setLoading(false); }
    }
    initialise();
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!profile) {
      setEvsOptions(null);
      setEvsOptionsError('');
      setEvsOptionsLoading(false);
      return undefined;
    }
    let active = true;
    setEvsOptionsLoading(true);
    setEvsOptionsError('');
    api.evsOptions(profile)
      .then((result) => { if (active) setEvsOptions(result); })
      .catch((error) => { if (active) setEvsOptionsError(error.message || 'Could not load EVS content.'); })
      .finally(() => { if (active) setEvsOptionsLoading(false); });
    return () => { active = false; };
  }, [profile]);

  function changeView(nextView, options = {}) {
    if (options.educationSystem) setProfileDraftSystem(options.educationSystem);
    if (options.topicId) setActiveEvsTopicId(options.topicId);
    if (options.difficulty) setActiveDifficulty(options.difficulty);
    if (nextView !== view) setViewHistory((history) => [...history, view]);
    setView(nextView);
    setMobileNavOpen(false);
    setGlobalError('');
  }

  function goBack() {
    const previous = viewHistory.length ? viewHistory[viewHistory.length - 1] : 'overview';
    setViewHistory((history) => history.slice(0, -1));
    setView(previous);
    setMobileNavOpen(false);
    setGlobalError('');
  }

  function goHome() {
    setViewHistory([]);
    setView('overview');
    setMobileNavOpen(false);
    setGlobalError('');
  }

  function handleProfileSaved(nextProfile) {
    setProfile(nextProfile);
    setProfileDraftSystem(nextProfile?.education_system || 'UNIVERSITY');
    try { localStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify(nextProfile)); }
    catch { setGlobalError('The profile is active for this session, but browser storage is unavailable.'); }
    const destination = nextProfile?.education_system === 'SCHOOL' ? 'school-curriculum' : 'college-curriculum';
    if (destination !== view) setViewHistory((history) => [...history, view]);
    setView(destination);
  }

  function handleAccountChanged(nextAccount) {
    setAccount(nextAccount || { authenticated: false, user: null });
    if (nextAccount?.authenticated) {
      const activeProfile = nextAccount.active_student?.profile || null;
      setProfile(activeProfile);
      if (activeProfile) {
        setProfileDraftSystem(activeProfile.education_system || 'UNIVERSITY');
        try { localStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify(activeProfile)); } catch { /* storage optional */ }
      } else {
        try { localStorage.removeItem(PROFILE_STORAGE_KEY); } catch { /* storage optional */ }
      }
    } else {
      try { localStorage.removeItem(PROFILE_STORAGE_KEY); } catch { /* storage optional */ }
      setProfile(null);
      setProfileDraftSystem('UNIVERSITY');
    }
  }

  function clearProfile() {
    try { localStorage.removeItem(PROFILE_STORAGE_KEY); } catch { /* Browser storage may be disabled. */ }
    setProfile(null);
    setProfileDraftSystem('UNIVERSITY');
    if (view !== 'curriculum') setViewHistory((history) => [...history, view]);
    setView('curriculum');
  }

  function startTopicQuiz(topicId, difficulty = '') {
    setActiveEvsTopicId(topicId);
    if (difficulty) setActiveDifficulty(difficulty);
    changeView('quiz', { topicId, difficulty });
  }

  const pageTitle = PAGE_LABELS[view] || 'Overview';
  return (
    <div className="app-shell">
      <Sidebar view={view} mobileNavOpen={mobileNavOpen} onViewChange={changeView} onClose={() => setMobileNavOpen(false)} profile={profile} apiReady={apiReady} loading={loading} />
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
          <div className="topbar-right"><span className="build-tag"><span className="build-dot" /> DEVELOPMENT PREVIEW</span><div className="avatar-chip">{profile?.student_name ? profile.student_name.trim().slice(0, 1).toUpperCase() : 'S'}</div></div>
        </header>
        <div className="page-content">
          {globalError && <div className="alert alert-error"><span>{globalError}</span><button onClick={() => setGlobalError('')} aria-label="Dismiss error"><X size={15} /></button></div>}
          {loading ? <div className="loading-screen"><span className="loading-spinner" /><span>Preparing your learning space…</span></div> : !apiReady ? <ApiUnavailable onRetry={() => window.location.reload()} /> : (
            <>
              {view === 'overview' && <Overview profile={profile} evsOptions={evsOptions} evsOptionsLoading={evsOptionsLoading} onNavigate={changeView} />}
              {view === 'accounts' && <Accounts account={account} onAccountChanged={handleAccountChanged} onNavigate={changeView} tokenAction={accountTokenAction} onTokenActionConsumed={clearAccountTokenAction} />}
              {view === 'curriculum' && <CurriculumView section="curriculum" curriculum={curriculum} educationOptions={educationOptions} profile={profile} onProfileSaved={handleProfileSaved} onClearProfile={clearProfile} onNavigate={changeView} initialEducationSystem={profileDraftSystem} />}
              {view === 'school-curriculum' && <CurriculumView section="school-curriculum" curriculum={curriculum} educationOptions={educationOptions} profile={profile} evsOptions={evsOptions} evsOptionsLoading={evsOptionsLoading} evsOptionsError={evsOptionsError} onProfileSaved={handleProfileSaved} onClearProfile={clearProfile} onNavigate={changeView} initialEducationSystem={profileDraftSystem} onStartTopic={startTopicQuiz} />}
              {view === 'college-curriculum' && <CurriculumView section="college-curriculum" curriculum={curriculum} educationOptions={educationOptions} profile={profile} evsOptions={evsOptions} evsOptionsLoading={evsOptionsLoading} evsOptionsError={evsOptionsError} onProfileSaved={handleProfileSaved} onClearProfile={clearProfile} onNavigate={changeView} initialEducationSystem={profileDraftSystem} onStartTopic={startTopicQuiz} />}
              {view === 'question-bank' && <QuestionBank evsOptions={evsOptions} profile={profile} loading={evsOptionsLoading} error={evsOptionsError} onNavigate={changeView} onStartTopic={startTopicQuiz} />}
              {view === 'quiz' && <QuizStudio options={evsOptions} optionsLoading={evsOptionsLoading} profile={profile} initialTopicId={activeEvsTopicId} initialDifficulty={activeDifficulty} onNavigate={changeView} />}
              {view === 'performance' && <Performance profile={profile} onNavigate={changeView} />}
              {view === 'ai-generator' && <AIQuestionGenerator profile={profile} evsOptions={evsOptions} aiStatus={aiStatus} onNavigate={changeView} />}
              {view === 'ai-tutor' && <EVSTutor profile={profile} evsOptions={evsOptions} aiStatus={aiStatus} initialTopicId={activeEvsTopicId} onNavigate={changeView} />}
              {view === 'learning-videos' && <LearningVideos profile={profile} evsOptions={evsOptions} initialTopicId={activeEvsTopicId} onNavigate={changeView} />}
              {view === 'learning-path' && <LearningPath profile={profile} onNavigate={changeView} />}
            </>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
