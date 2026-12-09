import { AlertCircle, ArrowRight, BookMarked, Leaf, LoaderCircle, ShieldCheck } from 'lucide-react';

export default function QuestionBank({ evsOptions, profile, loading, error, onNavigate, onStartTopic }) {
  return (
    <>
      <section className="page-heading-row"><div><div className="eyebrow">EVS / TOPICS & PRACTICE</div><h1>EVS question bank</h1><p className="page-lede">Browse environmental topics available for your saved school or college profile.</p></div><div className="catalogue-seal"><BookMarked size={17} /><span>EVS<br />BANK</span></div></section>
      {!profile ? <section className="panel curriculum-empty-panel"><div className="empty-icon"><BookMarked size={23} /></div><h3>Create an academic profile first</h3><p>EcoQuiz selects the appropriate school or college EVS bank using your profile.</p><button className="button button-primary" onClick={() => onNavigate('curriculum')}>Create profile <ArrowRight size={15} /></button></section> : loading ? <div className="syllabus-loading"><LoaderCircle className="spin" size={19} />Loading EVS question bank…</div> : error ? <div className="alert alert-error"><AlertCircle size={16} />{error}</div> : !evsOptions?.available ? <section className="panel curriculum-empty-panel"><div className="empty-icon"><AlertCircle size={23} /></div><h3>EVS questions are not imported for this profile yet</h3><p>{evsOptions?.content_note || 'A verified topic and question bank for the selected board/class or college context is not yet available.'}</p><button className="button button-outline" onClick={() => onNavigate(profile.education_system === 'SCHOOL' ? 'school-curriculum' : 'college-curriculum')}>View EVS coverage <ArrowRight size={15} /></button></section> : (
        <>
          <div className="evs-catalogue-summary"><ShieldCheck size={16} /><span>{evsOptions.question_count} EVS questions available · {profile.education_system === 'SCHOOL' ? 'Class-level environmental content; educator review pending.' : profile.scheme_code === '2022' ? 'Mapped to VTU BCS508 2022 Scheme Semester V; educator review pending.' : 'General college EVS practice; not university-syllabus mapped.'}</span></div>
          <section className="evs-topic-grid">
            {evsOptions.topics.map((topic) => <article className="panel evs-topic-card" key={topic.topic_id}><div className="evs-topic-card-top"><span className="eyebrow">{profile.education_system === 'SCHOOL' ? topic.chapter_title : profile.scheme_code === '2022' ? `BCS508 · MODULE ${topic.module_number}` : 'COLLEGE EVS'}</span><span className="evs-question-count">{topic.question_count} questions</span></div><h3>{topic.topic_name}</h3><p>{topic.topic_description || topic.alignment_note || 'Environmental topic practice.'}</p>{topic.concepts?.length > 0 && <div className="evs-concept-list">{topic.concepts.map((concept) => <span key={concept.concept_id}>{concept.concept_name}</span>)}</div>}<button className="button button-primary button-full" onClick={() => onStartTopic(topic.topic_id)}><Leaf size={15} /> Start topic quiz <ArrowRight size={15} /></button></article>)}
          </section>
        </>
      )}
    </>
  );
}
