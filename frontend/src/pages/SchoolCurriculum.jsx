import { AlertCircle, ArrowRight, BookOpen, ExternalLink, GraduationCap, Leaf, LoaderCircle, RefreshCw, ShieldCheck } from 'lucide-react';

export default function SchoolCurriculum({ profile, evsOptions, loading, error, onOpenProfile, onStartTopic }) {
  if (profile?.education_system !== 'SCHOOL') {
    return (
      <>
        <section className="page-heading-row"><div><div className="eyebrow">SCHOOL LEARNING / EVS</div><h1>School EVS</h1><p className="page-lede">Environmental topics for school learners, matched to their board, class, session and medium.</p></div><div className="catalogue-seal"><GraduationCap size={17} /><span>SCHOOL<br />EVS</span></div></section>
        <section className="panel curriculum-empty-panel"><div className="empty-icon"><BookOpen size={23} /></div><h3>No school profile is active</h3><p>Create a school profile to check whether a verified EVS topic catalogue and question bank are available for that exact selection.</p><button className="button button-primary" onClick={() => onOpenProfile('SCHOOL')}>Set up school profile <ArrowRight size={15} /></button></section>
      </>
    );
  }

  const available = Boolean(evsOptions?.available);
  return (
    <>
      <section className="page-heading-row"><div><div className="eyebrow">SCHOOL LEARNING / ENVIRONMENTAL STUDIES</div><h1>{profile.board_short_name} · {profile.level_label} EVS</h1><p className="page-lede">Only environmental topics and concepts are shown here. Other school subjects are intentionally excluded.</p></div><div className="catalogue-seal"><Leaf size={17} /><span>EVS<br />ONLY</span></div></section>
      <section className="panel evs-profile-strip">
        <div><span>BOARD</span><strong>{profile.board_short_name}</strong></div><div><span>CLASS</span><strong>{profile.level_label}</strong></div><div><span>SESSION</span><strong>{profile.academic_session}</strong></div><div><span>MEDIUM</span><strong>{profile.medium_of_instruction}</strong></div>
        <button className="text-button" onClick={() => onOpenProfile('SCHOOL')}>Edit profile <ArrowRight size={14} /></button>
      </section>
      {loading ? <div className="syllabus-loading"><LoaderCircle className="spin" size={19} />Loading EVS topics…</div> : error ? <div className="alert alert-error"><AlertCircle size={16} />{error}</div> : !available ? (
        <section className="panel curriculum-empty-panel"><div className="empty-icon"><AlertCircle size={23} /></div><div className="eyebrow">EVS BANK NOT IMPORTED</div><h3>No EVS bank for this exact profile yet</h3><p>{evsOptions?.content_note || 'The current school EVS pilot is CBSE Class 6, 2026–27, English medium. Other selections remain profile-only until source-verified environmental content is imported.'}</p></section>
      ) : (
        <>
          <div className="evs-catalogue-summary"><ShieldCheck size={16} /><span>{evsOptions.question_count} original practice drafts across {evsOptions.topics.length} EVS topics · {evsOptions.difficulty_guidance?.label || evsOptions.learner_stage} · Automated structure/mapping checks: {evsOptions.quality_report?.automated_status === 'AUTOMATED_QA_PASSED' ? 'passed' : 'review required'} · Human educator review: pending.</span></div>
          {evsOptions.scope_notice && <div className="evs-scope-note"><BookOpen size={15} /><span>{evsOptions.scope_notice}</span></div>}
          <section className="evs-topic-grid">
            {evsOptions.topics.map((topic) => (
              <article className="panel evs-topic-card" key={topic.topic_id}>
                <div className="evs-topic-card-top"><span className="eyebrow">{topic.chapter_id}</span><span className="evs-question-count">{topic.question_count} questions</span></div>
                <h3>{topic.topic_name}</h3><p>{topic.topic_description || topic.alignment_note}</p>
                <div className="evs-topic-chapter"><BookOpen size={14} /><span>{topic.chapter_title}</span></div>
                <div className="evs-concept-list">{(topic.concepts || []).map((concept) => <span key={concept.concept_id}>{concept.concept_name}</span>)}</div>
                <button className="button button-primary button-full" onClick={() => onStartTopic(topic.topic_id)}>Practise this topic <ArrowRight size={15} /></button>
              </article>
            ))}
          </section>
          {evsOptions.sources?.length > 0 && <section className="panel evs-sources-panel"><div className="panel-heading"><div><div className="eyebrow">CURRICULUM PROVENANCE</div><h3>Source references</h3></div><ShieldCheck size={18} /></div>{evsOptions.sources.map((source) => <a className="evs-source-row" href={source.source_url} key={source.source_id} target="_blank" rel="noreferrer"><span>{source.source_title}</span><ExternalLink size={14} /></a>)}</section>}
        </>
      )}
    </>
  );
}
