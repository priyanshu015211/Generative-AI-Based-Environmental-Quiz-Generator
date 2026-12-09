import { AlertCircle, ArrowRight, BookOpen, ExternalLink, GraduationCap, Leaf, ShieldCheck } from 'lucide-react';

export default function CollegeCurriculum({ profile, evsOptions, loading, error, onOpenProfile, onStartTopic }) {
  if (profile?.education_system !== 'UNIVERSITY') {
    return <section className="panel curriculum-empty-panel"><div className="empty-icon"><GraduationCap size={23} /></div><h3>No college profile is active</h3><p>Create a college profile to access general college-level EVS practice.</p><button className="button button-primary" onClick={() => onOpenProfile('UNIVERSITY')}>Set up college profile <ArrowRight size={15} /></button></section>;
  }
  return (
    <>
      <section className="page-heading-row"><div><div className="eyebrow">COLLEGE LEARNING / ENVIRONMENTAL STUDIES</div><h1>College EVS</h1><p className="page-lede">General environmental studies practice for college learners. The current bank is not mapped to a specific university course or semester.</p></div><div className="catalogue-seal"><Leaf size={17} /><span>COLLEGE<br />EVS</span></div></section>
      <section className="panel evs-profile-strip"><div><span>PROGRAMME</span><strong>{profile.program_name}</strong></div><div><span>SEMESTER</span><strong>{profile.semester_label}</strong></div><div><span>PATHWAY</span><strong>{profile.pathway_code === 'COMMON' ? 'Common' : `Scheme ${profile.pathway_code}`}</strong></div><button className="text-button" onClick={() => onOpenProfile('UNIVERSITY')}>Edit profile <ArrowRight size={14} /></button></section>
      {loading ? <div className="syllabus-loading">Loading college EVS topics…</div> : error ? <div className="alert alert-error"><AlertCircle size={16} />{error}</div> : !evsOptions?.available ? <section className="panel curriculum-empty-panel"><h3>College EVS bank unavailable</h3><p>{evsOptions?.content_note || 'No college EVS question bank is currently available.'}</p></section> : (
        <>
          <div className="evs-catalogue-summary"><ShieldCheck size={16} /><span>{evsOptions.question_count} general EVS questions across {evsOptions.topics.length} environmental topic areas. Questions are not claimed to be VTU examination questions or semester-syllabus mapped.</span></div>
          {evsOptions.environmental_courses?.length > 0 && <section className="panel environmental-course-panel"><div className="eyebrow">ENVIRONMENTAL COURSE RECORD IN SELECTED SEMESTER</div>{evsOptions.environmental_courses.map((course) => <div className="environmental-course-row" key={course.course_code}><div><strong>{course.course_code} · {course.course_title}</strong><p>{course.note}</p></div><span className="syllabus-status muted">Detailed EVS syllabus not imported</span></div>)}</section>}
          <section className="evs-topic-grid">
            {evsOptions.topics.map((topic) => <article className="panel evs-topic-card" key={topic.topic_id}><div className="evs-topic-card-top"><span className="eyebrow">COLLEGE EVS</span><span className="evs-question-count">{topic.question_count} questions</span></div><h3>{topic.topic_name}</h3><p>{topic.topic_description}</p><div className="evs-concept-list"><span>{topic.concepts?.[0]?.concept_name || topic.topic_name}</span></div><button className="button button-primary button-full" onClick={() => onStartTopic(topic.topic_id)}>Practise this topic <ArrowRight size={15} /></button></article>)}
          </section>
          <div className="evs-scope-note"><BookOpen size={16} /><span>The VTU catalogue is used only to identify the student's academic context and matching environmental course records. Non-EVS course names, modules and questions are not shown in the active learning experience.</span></div>
        </>
      )}
    </>
  );
}
