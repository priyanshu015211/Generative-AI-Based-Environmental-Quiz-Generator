import { useEffect, useState } from 'react';
import { Activity, AlertCircle, ArrowRight, Award, BarChart3, BookOpenCheck, CheckCircle2, Clock3, LoaderCircle, RefreshCw, Target, TrendingUp } from 'lucide-react';
import { api } from '../api.js';

function formatDate(value) {
  if (!value) return 'Date unavailable';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'Date unavailable';
  return new Intl.DateTimeFormat('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }).format(date);
}
function formatAccuracy(value) { return `${Number(value || 0).toFixed(1)}%`; }
function MetricCard({ icon: Icon, label, value, detail, tone = 'mint' }) {
  return <article className="stat-card performance-stat-card"><div className={`stat-icon ${tone}`}><Icon size={19} /></div><div className="stat-copy"><span>{label}</span><strong>{value}</strong><small>{detail}</small></div></article>;
}
function AccuracyBar({ value }) {
  const safe = Math.max(0, Math.min(100, Number(value) || 0));
  return <div className="performance-bar" role="img" aria-label={`${safe.toFixed(1)} percent accuracy`}><span style={{ width: `${safe}%` }} /></div>;
}
function StatusPill({ status, label }) { return <span className={`performance-status status-${String(status || '').toLowerCase()}`}>{label || status}</span>; }

export default function Performance({ learnerId, profile, onNavigate }) {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');

  async function loadSummary(refresh = false) {
    refresh ? setRefreshing(true) : setLoading(true);
    setError('');
    try { setSummary(await api.analyticsSummary(learnerId)); }
    catch (loadError) { setError(loadError.message || 'Could not load your EVS performance report.'); }
    finally { setLoading(false); setRefreshing(false); }
  }

  useEffect(() => {
    let active = true;
    api.analyticsSummary(learnerId).then((response) => { if (active) setSummary(response); })
      .catch((loadError) => { if (active) setError(loadError.message || 'Could not load your EVS performance report.'); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [learnerId]);

  if (loading) return <div className="performance-loading"><LoaderCircle className="spin" size={20} /><span>Calculating your EVS learning progress…</span></div>;

  const overall = summary?.overall || { attempt_count: 0, questions_answered: 0, correct_answers: 0, accuracy_percent: 0 };
  const evs = summary?.evs || { topics: [], concepts: [], weak_concepts: [], provisional_concepts: [], questions_answered: 0 };
  const hasAttempts = evs.attempt_count > 0;
  const recommendations = [
    ...(evs.weak_concepts || []).map((item) => ({ ...item, recommendation_type: 'CONFIRMED' })),
    ...(evs.provisional_concepts || []).map((item) => ({ ...item, recommendation_type: 'PROVISIONAL' })),
  ].slice(0, 8);

  return (
    <>
      <section className="page-heading-row performance-heading-row"><div><div className="eyebrow">YOUR LEARNING / EVS PROGRESS</div><h1>Performance</h1><p className="page-lede">Track your environmental topic accuracy, identify concepts to revisit and monitor recent EVS practice.</p></div><button className="button button-outline" onClick={() => loadSummary(true)} disabled={refreshing}>{refreshing ? <LoaderCircle className="spin" size={15} /> : <RefreshCw size={15} />} Refresh report</button></section>
      {error && <div className="alert alert-error"><AlertCircle size={16} /><span>{error}</span><button onClick={() => loadSummary(true)}>Retry</button></div>}
      {summary && <>
        <div className="performance-storage-note"><Clock3 size={15} /><span>{summary.retention_note}</span></div>
        <section className="stat-grid performance-stat-grid">
          <MetricCard icon={Activity} label="EVS quizzes completed" value={evs.attempt_count || 0} detail="Submitted environmental practice attempts" tone="mint" />
          <MetricCard icon={BookOpenCheck} label="EVS questions answered" value={evs.questions_answered || 0} detail={`${evs.correct_answers || 0} correct answers`} tone="peach" />
          <MetricCard icon={Target} label="EVS accuracy" value={formatAccuracy(evs.accuracy_percent)} detail="Weighted across EVS questions" tone="lavender" />
        </section>
        {!hasAttempts ? <section className="panel performance-empty-state"><div className="performance-empty-icon"><BarChart3 size={25} /></div><div className="eyebrow">YOUR FIRST EVS REPORT</div><h2>Complete an EVS quiz to see your progress.</h2><p>After submitting a topic quiz, EcoQuiz AI will show topic and concept accuracy. School and college attempts remain identified by their selected profile context.</p><div className="performance-empty-actions"><button className="button button-primary" onClick={() => onNavigate('question-bank')}>Explore EVS question bank <ArrowRight size={15} /></button><button className="button button-outline" onClick={() => onNavigate('quiz')}>Open EVS quiz studio</button></div></section> : <>
          <section className="panel performance-section"><div className="panel-heading"><div><div className="eyebrow">ENVIRONMENTAL TOPICS</div><h3>Topic performance</h3></div><span className="panel-index">{evs.topics.length} TOPICS</span></div>
            <div className="evs-performance-topic-list">{evs.topics.map((topic) => <article className="evs-performance-topic" key={topic.topic_id}><div className="performance-course-top"><div><span className="performance-course-code">EVS TOPIC {topic.chapter_title ? `· ${topic.chapter_title}` : ''}</span><h4>{topic.topic}</h4></div><strong className="performance-percent">{formatAccuracy(topic.accuracy_percent)}</strong></div><AccuracyBar value={topic.accuracy_percent} /><div className="performance-course-meta"><span>{topic.questions_answered} questions</span><span>{topic.correct_answers} correct</span><span>{topic.attempt_count} quizzes</span></div>{topic.concepts?.length > 0 && <div className="performance-concept-list">{topic.concepts.map((concept) => <div className="performance-concept-row" key={concept.concept_id}><span>{concept.concept}</span><span>{concept.correct_answers}/{concept.questions_answered} correct</span><StatusPill status={concept.status} label={concept.status_label} /></div>)}</div>}</article>)}</div>
          </section>
          <div className="performance-lower-grid">
            <section className="panel performance-section"><div className="panel-heading"><div><div className="eyebrow">PERSONALISED REVIEW</div><h3>EVS concepts to revisit</h3></div><div className="round-icon"><Target size={18} /></div></div>{recommendations.length ? <div className="performance-recommendations">{recommendations.map((item) => <article className="performance-recommendation" key={`${item.topic_id}-${item.concept_id}`}><div className="performance-recommendation-top"><span>{item.topic}</span><StatusPill status={item.status} label={item.recommendation_type === 'PROVISIONAL' ? 'Early signal' : item.status_label} /></div><strong>{item.concept}</strong><p>{item.recommendation}</p><div className="performance-recommendation-meta">{item.correct_answers}/{item.questions_answered} correct · {formatAccuracy(item.accuracy_percent)}</div></article>)}</div> : <div className="performance-inline-empty"><Award size={19} /><div><strong>No concepts currently need review.</strong><span>Complete more topic quizzes. A concept requires at least {summary.minimum_concept_sample_size} answered questions before it can be classified as strong, developing or needing review.</span></div></div>}</section>
            <section className="panel performance-section"><div className="panel-heading"><div><div className="eyebrow">RECENT ACTIVITY</div><h3>Latest EVS attempts</h3></div><div className="round-icon"><TrendingUp size={18} /></div></div>{summary.recent_attempts.filter((item) => item.mode === 'EVS').length ? <div className="performance-recent-list">{summary.recent_attempts.filter((item) => item.mode === 'EVS').map((attempt) => <article className="performance-recent-item" key={attempt.attempt_id}><div className="performance-recent-icon"><CheckCircle2 size={15} /></div><div className="performance-recent-copy"><strong>{attempt.label}</strong><span>{attempt.education_system === 'SCHOOL' ? 'School EVS' : 'College EVS'} · {formatDate(attempt.completed_at)}</span></div><div className="performance-recent-score"><strong>{attempt.score}/{attempt.total}</strong><small>{formatAccuracy(attempt.accuracy_percent)}</small></div></article>)}</div> : <p className="performance-muted">No completed EVS attempts yet.</p>}<div className="performance-general-note"><TrendingUp size={15} /><span>Only EVS quizzes contribute to this report. Unrelated course data is excluded from the active performance dashboard.</span></div></section>
          </div>
        </>}
        <div className="performance-general-note"><Clock3 size={15} /><span>Current storage is in API memory and is cleared when the backend restarts. Permanent accounts and database storage remain deferred.</span></div>
      </>}
    </>
  );
}
