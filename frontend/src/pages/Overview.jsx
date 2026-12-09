import { AlertCircle, ArrowDownRight, ArrowRight, ArrowUpRight, BookOpen, ClipboardCheck, Clock3, GraduationCap, Leaf, Sparkles, Sprout, Target } from 'lucide-react';

function Overview({ profile, evsOptions, evsOptionsLoading, onNavigate }) {
  const firstName = profile?.student_name?.trim()?.split(/\s+/)[0];
  const todayLabel = new Intl.DateTimeFormat('en-GB', { weekday: 'long', day: '2-digit', month: 'long', year: 'numeric' }).format(new Date()).toUpperCase();
  const isSchool = profile?.education_system === 'SCHOOL';
  const profileLevel = profile?.level_label || profile?.semester_label || 'Academic profile';
  const profileProgram = profile?.program_name || profile?.board_short_name || profile?.board_name || 'Learning pathway';
  const topicCount = evsOptions?.available ? evsOptions.topics.length : 0;
  const questionCount = evsOptions?.available ? evsOptions.question_count : 0;
  const curriculumTarget = isSchool ? 'school-curriculum' : profile?.education_system === 'UNIVERSITY' ? 'college-curriculum' : 'curriculum';

  return (
    <>
      <section className="welcome-row"><div><div className="eyebrow">{todayLabel} <span className="eyebrow-rule" /></div><h1>{firstName ? `Welcome back, ${firstName}.` : 'Make room for a greener mind.'}</h1><p className="page-lede">An environmental learning space for school and college students. Explore EVS topics, practise, and understand your results.</p></div><div className="welcome-stamp"><Sprout size={18} /><span>LEARN WITH PURPOSE</span></div></section>

      <section className="hero-panel"><div className="hero-orbit orbit-one" /><div className="hero-orbit orbit-two" /><div className="hero-copy"><div className="hero-kicker"><Sparkles size={14} /> ENVIRONMENTAL LEARNING STARTS HERE</div><h2>Small steps.<br /><em>Lasting impact.</em></h2><p>Build environmental understanding through focused topics, age-appropriate EVS practice and clear feedback.</p><div className="hero-actions"><button className="button button-light" onClick={() => onNavigate('quiz')}>Start an EVS quiz <ArrowRight size={16} /></button><button className="text-button text-button-light" onClick={() => onNavigate('question-bank')}>Explore EVS topics <ArrowUpRight size={15} /></button><button className="text-button text-button-light" onClick={() => onNavigate('performance')}>View performance <ArrowUpRight size={15} /></button></div></div><div className="hero-art" aria-hidden="true"><div className="hero-art-ring" /><div className="hero-leaf leaf-back"><Leaf size={106} strokeWidth={1.05} /></div><div className="hero-leaf leaf-front"><Sprout size={118} strokeWidth={1.05} /></div><div className="hero-art-caption"><span>01</span><span>GROW YOUR<br />KNOWLEDGE</span></div></div><div className="hero-index">EQ / EVS</div></section>

      <section className="stat-grid">
        <StatCard icon={GraduationCap} label="Learning pathway" value={profile ? (isSchool ? 'School' : 'College') : 'Not set'} detail={profile ? profileLevel : 'Create your academic profile'} tone="mint" />
        <StatCard icon={Leaf} label="EVS topic areas" value={evsOptionsLoading ? '…' : String(topicCount)} detail={evsOptions?.available ? 'Available for this profile' : 'Profile-specific bank coverage'} tone="peach" />
        <StatCard icon={ClipboardCheck} label="EVS practice questions" value={evsOptionsLoading ? '…' : String(questionCount)} detail={evsOptions?.available ? 'Ready to practise' : 'No matching bank yet'} tone="lavender" />
      </section>

      <section className="content-grid dashboard-grid">
        <div className="panel academic-panel"><div className="panel-heading"><div><div className="eyebrow">YOUR ACADEMIC SPACE</div><h3>{profile ? 'Your learning pathway' : 'Set up your learning pathway'}</h3></div><span className="panel-index">01 / PROFILE</span></div>
          {profile ? <><div className="profile-summary"><div className="profile-monogram"><GraduationCap size={25} /></div><div className="profile-main-copy"><strong>{profileProgram}</strong><span>{profile.authority || profile.board_name || 'Academic profile'} · {profileLevel}</span></div><span className="verified-tag">PROFILE SAVED</span></div><div className="profile-detail-row">{isSchool ? <><div><span>BOARD</span><strong>{profile.board_short_name}</strong></div><div><span>SESSION</span><strong>{profile.academic_session}</strong></div><div><span>EVS BANK</span><strong>{evsOptions?.available ? 'Available' : 'Not imported'}</strong></div></> : <><div><span>SEMESTER</span><strong>{profile.semester_label}</strong></div><div><span>PATHWAY</span><strong>{profile.pathway_code === 'COMMON' ? 'Common' : `Scheme ${profile.pathway_code}`}</strong></div><div><span>EVS BANK</span><strong>{evsOptions?.available ? 'General practice' : 'Unavailable'}</strong></div></>}</div><button className="button button-outline button-full" onClick={() => onNavigate(curriculumTarget)}>View EVS learning path <ArrowRight size={15} /></button></> : <div className="profile-empty"><div className="empty-illustration"><GraduationCap size={34} /></div><p>Choose school education (CBSE, CISCE or Karnataka State Board) or a college pathway to load appropriate EVS practice.</p><button className="button button-primary" onClick={() => onNavigate('curriculum')}>Create academic profile <ArrowRight size={15} /></button></div>}
        </div>

        <div className="panel practice-panel"><div className="panel-heading"><div><div className="eyebrow">PRACTISE & REFLECT</div><h3>EVS quick practice</h3></div><div className="round-icon"><ClipboardCheck size={19} /></div></div><p className="panel-copy">{evsOptions?.available ? 'Choose an environmental topic from your profile-specific question bank.' : 'Save a school or college profile to check available EVS topics and questions.'}</p>{evsOptions?.available ? <div className="practice-topic-cloud">{evsOptions.topics.slice(0, 6).map((topic, index) => <span key={topic.topic_id} className={`topic-pill topic-${index % 4}`}>{topic.topic_name}</span>)}</div> : <div className="evs-empty-inline"><Leaf size={17} /><span>{evsOptionsLoading ? 'Checking available EVS content…' : 'No matching EVS bank for the current profile yet.'}</span></div>}<div className="practice-bottom"><div className="practice-time"><Clock3 size={15} /> 3–5 questions <span>·</span> Instant review</div><button className="button button-primary button-full" onClick={() => onNavigate(profile ? (evsOptions?.available ? 'quiz' : curriculumTarget) : 'curriculum')}>{profile && evsOptions?.available ? 'Open EVS quiz studio' : profile ? 'View EVS coverage' : 'Create profile'} <ArrowRight size={15} /></button></div></div>
      </section>

      <section className="bottom-note"><div className="note-icon"><AlertCircle size={17} /></div><div><strong>EcoQuiz AI is EVS-only</strong><p>Academic profiles are used to select appropriate environmental content. Mathematics, languages, engineering subjects and unrelated question banks are not part of the active learning experience.</p></div></section>
    </>
  );
}

function StatCard({ icon: Icon, label, value, detail, tone }) {
  return <div className="stat-card"><div className={`stat-icon ${tone}`}><Icon size={18} /></div><div className="stat-copy"><span>{label}</span><strong>{value}</strong><small>{detail}</small></div><ArrowDownRight className="stat-decoration" size={18} /></div>;
}

export default Overview;
