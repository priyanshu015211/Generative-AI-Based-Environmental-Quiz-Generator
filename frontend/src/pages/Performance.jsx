import { useEffect, useState } from 'react';
import {
  Activity, AlertCircle, ArrowRight, Award, BarChart3, BookOpenCheck,
  CheckCircle2, Clock3, LoaderCircle, RefreshCw, Target, TrendingUp,
} from 'lucide-react';
import { api } from '../api.js';

function formatDate(value) {
  if (!value) return 'Date unavailable';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'Date unavailable';
  return new Intl.DateTimeFormat('en-IN', {
    day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
  }).format(date);
}

function formatAccuracy(value) {
  return `${Number(value || 0).toFixed(1)}%`;
}

function MetricCard({ icon: Icon, label, value, detail, tone = 'mint' }) {
  return (
    <article className="stat-card performance-stat-card">
      <div className={`stat-icon ${tone}`}><Icon size={19} /></div>
      <div className="stat-copy"><span>{label}</span><strong>{value}</strong><small>{detail}</small></div>
    </article>
  );
}

function AccuracyBar({ value, tone = 'default' }) {
  const safeValue = Math.max(0, Math.min(100, Number(value) || 0));
  return (
    <div className={`performance-bar ${tone}`} role="img" aria-label={`${safeValue.toFixed(1)} percent accuracy`}>
      <span style={{ width: `${safeValue}%` }} />
    </div>
  );
}

function StatusPill({ status, label }) {
  return <span className={`performance-status status-${String(status || '').toLowerCase()}`}>{label || status}</span>;
}

function Performance({ learnerId, profile, onNavigate }) {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');

  async function loadSummary(isRefresh = false) {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    setError('');
    try {
      const response = await api.analyticsSummary(learnerId);
      setSummary(response);
    } catch (loadError) {
      setError(loadError.message || 'Could not load your performance report.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  useEffect(() => {
    let active = true;
    async function initialise() {
      setLoading(true);
      setError('');
      try {
        const response = await api.analyticsSummary(learnerId);
        if (active) setSummary(response);
      } catch (loadError) {
        if (active) setError(loadError.message || 'Could not load your performance report.');
      } finally {
        if (active) setLoading(false);
      }
    }
    initialise();
    return () => { active = false; };
  }, [learnerId]);

  if (loading) {
    return <div className="performance-loading"><LoaderCircle className="spin" size={20} /><span>Calculating your learning progress…</span></div>;
  }

  const overall = summary?.overall || { attempt_count: 0, questions_answered: 0, correct_answers: 0, accuracy_percent: 0 };
  const curriculum = summary?.curriculum || { courses: [], concepts: [], weak_concepts: [], provisional_concepts: [] };
  const hasAttempts = overall.attempt_count > 0;
  const recommendations = [
    ...(curriculum.weak_concepts || []).map((item) => ({ ...item, recommendation_type: 'CONFIRMED' })),
    ...(curriculum.provisional_concepts || []).map((item) => ({ ...item, recommendation_type: 'PROVISIONAL' })),
  ].slice(0, 6);

  return (
    <>
      <section className="page-heading-row performance-heading-row">
        <div>
          <div className="eyebrow">YOUR LEARNING / PROGRESS REPORT</div>
          <h1>Performance</h1>
          <p className="page-lede">{profile?.education_system === 'SCHOOL' ? 'Review your general practice activity. Class- and board-specific performance will appear after verified school question banks are added.' : 'See how your practice is developing across courses, modules, and mapped concepts.'}</p>
        </div>
        <button className="button button-outline" onClick={() => loadSummary(true)} disabled={refreshing}>
          {refreshing ? <LoaderCircle className="spin" size={15} /> : <RefreshCw size={15} />} Refresh report
        </button>
      </section>

      {error && <div className="alert alert-error"><AlertCircle size={16} /><span>{error}</span><button onClick={() => loadSummary(true)}>Retry</button></div>}

      {summary && (
        <>
          <div className="performance-storage-note">
            <Clock3 size={15} />
            <span>{summary.retention_note}</span>
          </div>

          <section className="stat-grid performance-stat-grid">
            <MetricCard icon={ClipboardIcon} label="Completed quizzes" value={overall.attempt_count} detail="Submitted practice attempts" tone="mint" />
            <MetricCard icon={BookOpenCheck} label="Questions answered" value={overall.questions_answered} detail={`${overall.correct_answers} correct answers`} tone="peach" />
            <MetricCard icon={Target} label="Overall accuracy" value={formatAccuracy(overall.accuracy_percent)} detail="Weighted across answered questions" tone="lavender" />
          </section>

          {!hasAttempts ? (
            <section className="panel performance-empty-state">
              <div className="performance-empty-icon"><BarChart3 size={25} /></div>
              <div className="eyebrow">YOUR FIRST REPORT</div>
              <h2>Complete a quiz to see your progress.</h2>
              <p>Your overall scores will appear after you submit a quiz. {profile?.education_system === 'SCHOOL' ? 'School subject and chapter reports will become available when verified board-specific questions are added.' : 'Course and concept reports require a mapped curriculum question-bank quiz.'}</p>
              <div className="performance-empty-actions">
                {profile?.education_system !== 'SCHOOL' && <button className="button button-primary" onClick={() => onNavigate('question-bank')}>Open question bank <ArrowRight size={15} /></button>}
                <button className="button button-outline" onClick={() => onNavigate('quiz')}>Environmental quiz</button>
              </div>
            </section>
          ) : (
            <>
              <section className="panel performance-section">
                <div className="panel-heading">
                  <div><div className="eyebrow">ACADEMIC PRACTICE</div><h3>Course performance</h3></div>
                  <span className="panel-index">{curriculum.courses.length} COURSES</span>
                </div>
                {curriculum.courses.length ? (
                  <div className="performance-course-list">
                    {curriculum.courses.map((course) => (
                      <article className="performance-course-card" key={course.course_code}>
                        <div className="performance-course-top">
                          <div><span className="performance-course-code">{course.course_code} · SEM {course.semester || '—'}</span><h4>{course.course_title}</h4></div>
                          <strong className="performance-percent">{formatAccuracy(course.accuracy_percent)}</strong>
                        </div>
                        <AccuracyBar value={course.accuracy_percent} />
                        <div className="performance-course-meta"><span>{course.questions_answered} questions</span><span>{course.correct_answers} correct</span><span>{course.attempt_count} quizzes</span></div>
                        <div className="performance-module-list">
                          {course.modules.map((module) => (
                            <div className="performance-module-row" key={`${course.course_code}-${module.module_number}`}>
                              <div className="performance-module-copy">
                                <span>MODULE {String(module.module_number).padStart(2, '0')}</span>
                                <strong>{module.module_title}</strong>
                                <small>{module.questions_answered} questions · {module.correct_answers} correct</small>
                              </div>
                              <div className="performance-module-score"><strong>{formatAccuracy(module.accuracy_percent)}</strong><AccuracyBar value={module.accuracy_percent} /></div>
                              <div className="performance-concept-list">
                                {module.concepts.map((concept) => (
                                  <div className="performance-concept-row" key={concept.concept}>
                                    <span>{concept.concept}</span>
                                    <span>{concept.questions_answered} attempt{concept.questions_answered === 1 ? '' : 's'}</span>
                                    <StatusPill status={concept.status} label={concept.status_label} />
                                  </div>
                                ))}
                              </div>
                            </div>
                          ))}
                        </div>
                      </article>
                    ))}
                  </div>
                ) : (
                  <div className="performance-inline-empty">
                    <BookOpenCheck size={19} />
                    <div><strong>No curriculum-linked attempts yet.</strong><span>{profile?.education_system === 'SCHOOL' ? 'School subject, chapter, and concept reports will appear after the selected board/class question bank is imported and mapped.' : 'Environmental quizzes contribute to overall accuracy. Course, module, and concept reports appear after a mapped question-bank quiz.'}</span></div>
                  </div>
                )}
              </section>

              <div className="performance-lower-grid">
                <section className="panel performance-section">
                  <div className="panel-heading"><div><div className="eyebrow">PERSONALISED REVIEW</div><h3>Topics to revisit</h3></div><div className="round-icon"><Target size={18} /></div></div>
                  {recommendations.length ? (
                    <div className="performance-recommendations">
                      {recommendations.map((item) => (
                        <article className="performance-recommendation" key={`${item.course_code}-${item.module_number}-${item.concept}`}>
                          <div className="performance-recommendation-top">
                            <span>{item.course_code} · MODULE {item.module_number}</span>
                            <StatusPill status={item.status} label={item.recommendation_type === 'PROVISIONAL' ? 'Early signal' : item.status_label} />
                          </div>
                          <strong>{item.concept}</strong>
                          <p>{item.recommendation}</p>
                          <div className="performance-recommendation-meta">{item.correct_answers}/{item.questions_answered} correct · {formatAccuracy(item.accuracy_percent)}</div>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <div className="performance-inline-empty">
                      <Award size={19} />
                      <div><strong>No confirmed weak concepts.</strong><span>Complete more mapped quizzes. EcoQuiz waits for at least {summary.minimum_concept_sample_size} responses per concept before labelling a concept as needing review.</span></div>
                    </div>
                  )}
                </section>

                <section className="panel performance-section">
                  <div className="panel-heading"><div><div className="eyebrow">RECENT ACTIVITY</div><h3>Latest attempts</h3></div><div className="round-icon"><Activity size={18} /></div></div>
                  {summary.recent_attempts.length ? (
                    <div className="performance-recent-list">
                      {summary.recent_attempts.map((attempt) => (
                        <article className="performance-recent-item" key={attempt.attempt_id}>
                          <div className="performance-recent-icon"><CheckCircle2 size={15} /></div>
                          <div className="performance-recent-copy"><strong>{attempt.label}</strong><span>{attempt.mode === 'CURRICULUM' ? (attempt.module_title || 'All modules') : 'Environmental practice'} · {formatDate(attempt.completed_at)}</span></div>
                          <div className="performance-recent-score"><strong>{attempt.score}/{attempt.total}</strong><small>{formatAccuracy(attempt.accuracy_percent)}</small></div>
                        </article>
                      ))}
                    </div>
                  ) : <p className="performance-muted">No completed attempts yet.</p>}
                  <div className="performance-general-note"><TrendingUp size={15} /><span>{summary.general.questions_answered} environmental practice questions are included in overall metrics but are not assigned to {profile?.education_system === 'SCHOOL' ? 'school-board' : 'VTU'} curriculum concepts.</span></div>
                </section>
              </div>
            </>
          )}
        </>
      )}
    </>
  );
}

function ClipboardIcon(props) {
  return <BarChart3 {...props} />;
}

export default Performance;
