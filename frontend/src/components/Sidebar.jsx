import { BookMarked, ClipboardCheck, LayoutDashboard, Leaf, GraduationCap, ArrowUpRight, X, BarChart3, School, UserRound, Sparkles, Bot, Youtube, Route, ShieldCheck } from 'lucide-react';

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'accounts', label: 'Accounts & family', icon: ShieldCheck },
  { id: 'curriculum', label: 'Academic profile', icon: UserRound },
  { id: 'school-curriculum', label: 'School EVS', icon: School },
  { id: 'college-curriculum', label: 'College EVS', icon: GraduationCap },
  { id: 'question-bank', label: 'EVS question bank', icon: BookMarked },
  { id: 'quiz', label: 'EVS quiz studio', icon: ClipboardCheck },
  { id: 'performance', label: 'Performance', icon: BarChart3 },
  { id: 'learning-path', label: 'Learning path', icon: Route },
  { id: 'ai-generator', label: 'AI question generator', icon: Sparkles },
  { id: 'ai-tutor', label: 'EVS learning tutor', icon: Bot },
  { id: 'learning-videos', label: 'Learning videos', icon: Youtube },
];

function Sidebar({ view, mobileNavOpen, onViewChange, onClose, profile, apiReady, loading }) {
  const profileDestination = profile?.education_system === 'SCHOOL'
    ? 'school-curriculum'
    : profile?.education_system === 'UNIVERSITY'
      ? 'college-curriculum'
      : 'curriculum';

  return (
    <>
      <aside className={`sidebar ${mobileNavOpen ? 'sidebar-open' : ''}`}>
        <div className="brand-lockup">
          <div className="brand-symbol"><Leaf size={20} strokeWidth={2.4} /></div>
          <div>
            <div className="brand-title">ecoquiz<span>AI</span></div>
            <div className="brand-subtitle">LEARNING STUDIO</div>
          </div>
          <button className="icon-button sidebar-close" onClick={onClose} aria-label="Close navigation"><X size={18} /></button>
        </div>

        <div className="sidebar-label">WORKSPACE</div>
        <nav className="side-nav" aria-label="Main navigation">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const active = view === id;
            return (
              <button key={id} className={`nav-item ${active ? 'active' : ''}`} onClick={() => onViewChange(id)} aria-current={view === id ? 'page' : undefined}>
                <Icon size={18} strokeWidth={1.9} />
                <span>{label}</span>
                {view === id && <span className="nav-active-dot" />}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-divider" />
        <div className="sidebar-label">YOUR LEARNING PATH</div>
        <div className="path-card">
          <div className="path-card-icon"><GraduationCap size={17} /></div>
          {profile ? (
            <>
              <div className="path-card-title">{profile.level_label || profile.semester_label || 'Academic profile'}</div>
              <div className="path-card-copy">{profile.program_name || profile.board_short_name || profile.board_name}</div>
              <button className="path-card-action" onClick={() => onViewChange(profileDestination)}>{profile.education_system === 'SCHOOL' ? 'View school EVS' : 'View college EVS'} <ArrowUpRight size={13} /></button>
            </>
          ) : (
            <>
              <div className="path-card-title">Not set up yet</div>
              <div className="path-card-copy">Add your academic details to access the right EVS question bank.</div>
              <button className="path-card-action" onClick={() => onViewChange('curriculum')}>Set up profile <ArrowUpRight size={13} /></button>
            </>
          )}
        </div>

        <div className="sidebar-bottom">
          <div className={`api-status ${apiReady ? 'online' : 'offline'}`}>
            <span className="status-dot" />
            {apiReady ? 'API connected' : loading ? 'Connecting to API' : 'API unavailable'}
          </div>
          <div className="sidebar-footnote">A greener mind starts with one good question.</div>
          <div className="version-line">ECOQUIZ AI <span>·</span> FOUNDATION BUILD</div>
        </div>
      </aside>
      {mobileNavOpen && <button className="mobile-scrim" onClick={onClose} aria-label="Close navigation overlay" />}
    </>
  );
}

export default Sidebar;
