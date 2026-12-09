import { AlertCircle, ArrowDownRight, ArrowRight, ArrowUpRight, BadgeCheck, BookOpen, CircleHelp, ClipboardCheck, Clock3, GraduationCap, Leaf, Sparkles, Sprout, Target } from 'lucide-react';

function Overview({ profile, profileCourses, curriculum, quizOptions, onNavigate }) {
  const curriculumTarget = profile?.education_system === 'SCHOOL' ? 'school-curriculum' : profile?.education_system === 'UNIVERSITY' ? 'college-curriculum' : 'curriculum';
  const firstName = profile?.student_name?.trim()?.split(/\s+/)[0];
  const todayLabel = new Intl.DateTimeFormat('en-GB', { weekday: 'long', day: '2-digit', month: 'long', year: 'numeric' }).format(new Date()).toUpperCase();
  const courseCount = profile?.course_count || 0;
  const profileLevel = profile?.level_label || profile?.semester_label || 'Academic profile';
  const profileProgram = profile?.program_name || profile?.board_short_name || profile?.board_name || 'Learning pathway';
  const isSchoolProfile = profile?.education_system === 'SCHOOL';
  const totalQuestions = Object.values(quizOptions.topic_format_counts || {}).reduce(
    (sum, formats) => sum + Object.values(formats).reduce((a, b) => a + b, 0), 0,
  );
  return (
    <>
      <section className="welcome-row">
        <div>
          <div className="eyebrow">{todayLabel} <span className="eyebrow-rule" /></div>
          <h1>{firstName ? `Welcome back, ${firstName}.` : 'Make room for a greener mind.'}</h1>
          <p className="page-lede">A focused place to explore environmental ideas, practise what you know, and build better learning habits.</p>
        </div>
        <div className="welcome-stamp"><Sprout size={18} /><span>LEARN WITH PURPOSE</span></div>
      </section>

      <section className="hero-panel">
        <div className="hero-orbit orbit-one" />
        <div className="hero-orbit orbit-two" />
        <div className="hero-copy">
          <div className="hero-kicker"><Sparkles size={14} /> YOUR LEARNING JOURNEY STARTS HERE</div>
          <h2>Small steps.<br /><em>Lasting impact.</em></h2>
          <p>Turn environmental curiosity into clear understanding. Start with a quick practice quiz or review your school or college learning pathway.</p>
          <div className="hero-actions">
            <button className="button button-light" onClick={() => onNavigate('quiz')}>Start a quiz <ArrowRight size={16} /></button>
            <button className="text-button text-button-light" onClick={() => onNavigate(curriculumTarget)}>Explore curriculum <ArrowUpRight size={15} /></button>
            <button className="text-button text-button-light" onClick={() => onNavigate('performance')}>View performance <ArrowUpRight size={15} /></button>
          </div>
        </div>
        <div className="hero-art" aria-hidden="true">
          <div className="hero-art-ring" />
          <div className="hero-leaf leaf-back"><Leaf size={106} strokeWidth={1.05} /></div>
          <div className="hero-leaf leaf-front"><Sprout size={118} strokeWidth={1.05} /></div>
          <div className="hero-art-caption"><span>01</span><span>GROW YOUR<br />KNOWLEDGE</span></div>
        </div>
        <div className="hero-index">EQ / 001</div>
      </section>

      <section className="stat-grid">
        <StatCard icon={BookOpen} label="VTU semester groups" value={curriculum.semesters.length.toString()} detail="Current college catalogue" tone="mint" />
        <StatCard icon={CircleHelp} label="Practice questions" value={totalQuestions.toString()} detail="Prepared environmental bank" tone="peach" />
        <StatCard icon={Target} label="Learning profile" value={profile ? 'Ready' : 'Not set'} detail={profile ? `${profileLevel} · ${profile.pathway_name || profile.stage_label || ''}` : 'Set your school or college pathway'} tone="lavender" />
      </section>

      <section className="content-grid dashboard-grid">
        <div className="panel academic-panel">
          <div className="panel-heading">
            <div><div className="eyebrow">YOUR ACADEMIC SPACE</div><h3>{profile ? 'Your learning pathway' : 'Set up your learning pathway'}</h3></div>
            <span className="panel-index">01 / PROFILE</span>
          </div>
          {profile ? (
            <>
              <div className="profile-summary">
                <div className="profile-monogram"><GraduationCap size={25} /></div>
                <div className="profile-main-copy"><strong>{profileProgram}</strong><span>{profile.authority} · {profileLevel}</span></div>
                <span className="verified-tag">{isSchoolProfile ? 'PROFILE SAVED' : <><BadgeCheck size={14} /> VERIFIED CATALOGUE</>}</span>
              </div>
              {isSchoolProfile ? (
                <>
                  <div className="profile-detail-row">
                    <div><span>BOARD</span><strong>{profile.board_short_name}</strong></div>
                    <div><span>ACADEMIC SESSION</span><strong>{profile.academic_session}</strong></div>
                    <div><span>SUBJECT CATALOGUE</span><strong>Pending import</strong></div>
                  </div>
                  <p className="panel-copy">Your school pathway is saved. Board-specific subjects and chapters will appear after curriculum verification.</p>
                </>
              ) : (
                <>
                  <div className="profile-detail-row">
                    <div><span>SCHEME</span><strong>{profile.scheme_code}</strong></div>
                    <div><span>PATHWAY</span><strong>{profile.pathway_name.split('—')[0].trim()}</strong></div>
                    <div><span>COURSE RECORDS</span><strong>{courseCount}</strong></div>
                  </div>
                  <div className="course-preview-list">
                    {profileCourses.slice(0, 3).map((course) => (
                      <div className="course-preview-row" key={`${course.semester}-${course.course_code || course.slot_identifier}`}>
                        <span className="course-code">{course.course_code || course.slot_identifier}</span>
                        <span className="course-title">{course.course_title}</span>
                        <span className="course-credits">{course.credit_points ?? course.credit_label ?? '—'} cr</span>
                      </div>
                    ))}
                  </div>
                </>
              )}
              <button className="button button-outline button-full" onClick={() => onNavigate(curriculumTarget)}>{isSchoolProfile ? 'View school profile' : 'View full course list'} <ArrowRight size={15} /></button>
            </>
          ) : (
            <div className="profile-empty">
              <div className="empty-illustration"><GraduationCap size={34} /></div>
              <p>Choose school education (CBSE, CISCE or Karnataka State Board) or the currently loaded VTU college pathway.</p>
              <button className="button button-primary" onClick={() => onNavigate(curriculumTarget)}>Create academic profile <ArrowRight size={15} /></button>
            </div>
          )}
        </div>

        <div className="panel practice-panel">
          <div className="panel-heading">
            <div><div className="eyebrow">PRACTISE & REFLECT</div><h3>Quick practice</h3></div>
            <div className="round-icon"><ClipboardCheck size={19} /></div>
          </div>
          <p className="panel-copy">Build confidence with short environmental quizzes from the current sample question bank.</p>
          <div className="practice-topic-cloud">
            {quizOptions.topics.slice(0, 6).map((topic, index) => <span key={topic} className={`topic-pill topic-${index % 4}`}>{topic}</span>)}
          </div>
          <div className="practice-bottom">
            <div className="practice-time"><Clock3 size={15} /> 3–5 questions <span>·</span> Instant review</div>
            <button className="button button-primary button-full" onClick={() => onNavigate('quiz')}>Open quiz studio <ArrowRight size={15} /></button>
          </div>
        </div>
      </section>

      <section className="bottom-note">
        <div className="note-icon"><AlertCircle size={17} /></div>
        <div><strong>One thing to know about this build</strong><p>School profiles and a VTU college profile can be created separately. School subject catalogues are not imported yet; the environmental practice bank remains available while board-specific content is prepared.</p></div>
      </section>
    </>
  );
}

function StatCard({ icon: Icon, label, value, detail, tone }) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${tone}`}><Icon size={18} /></div>
      <div className="stat-copy"><span>{label}</span><strong>{value}</strong><small>{detail}</small></div>
      <ArrowDownRight className="stat-decoration" size={18} />
    </div>
  );
}

export default Overview;
