import { useEffect, useMemo, useState } from 'react';
import { AlertCircle, ArrowRight, BookOpen, CheckCircle2, ClipboardCheck, Leaf, LoaderCircle, RotateCcw, ShieldCheck, X } from 'lucide-react';
import { api } from '../api.js';

export default function QuizStudio({ profile, options, optionsLoading, learnerId, initialTopicId, initialDifficulty, onNavigate }) {
  const [topicId, setTopicId] = useState(initialTopicId || '');
  const [difficulty, setDifficulty] = useState(initialDifficulty || 'Easy');
  const [questionType, setQuestionType] = useState('Mixed');
  const [count, setCount] = useState(3);
  const [quiz, setQuiz] = useState(null);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const isSchool = profile?.education_system === 'SCHOOL';
  const topic = useMemo(() => options?.topics?.find((item) => item.topic_id === topicId) || options?.topics?.[0], [options, topicId]);
  const formatCounts = options?.topic_format_counts?.[topic?.topic_id] || {};
  const questionTypes = topic?.question_types || [];
  const availableCount = Number(formatCounts[questionType] || 0);
  const countChoices = (options?.question_counts || [3, 4, 5]).filter((value) => value <= availableCount);
  const canCreate = Boolean(profile && options?.available && topic && availableCount >= count && countChoices.includes(count));

  useEffect(() => {
    if (!options?.topics?.length) return;
    const selected = options.topics.find((item) => item.topic_id === initialTopicId) || options.topics[0];
    setTopicId(selected.topic_id);
    const firstType = selected.question_types?.[0] || 'Mixed';
    setQuestionType(firstType);
    const requestedDifficulty = initialDifficulty && options.difficulties?.includes(initialDifficulty) ? initialDifficulty : (options.difficulties?.[0] || 'Easy');
    setDifficulty(requestedDifficulty);
    const topicCounts = options.topic_format_counts?.[selected.topic_id] || {};
    const firstCount = (options.question_counts || [3, 4, 5]).find((value) => value <= (topicCounts[firstType] || 0)) || 3;
    setCount(firstCount);
    setQuiz(null); setResult(null); setAnswers({});
  }, [options?.bank_id, initialTopicId, initialDifficulty]);

  useEffect(() => {
    if (!questionTypes.length) return;
    if (options?.difficulties?.length && !options.difficulties.includes(difficulty)) setDifficulty(options.difficulties[0]);
    if (!questionTypes.includes(questionType)) {
      const nextType = questionTypes[0];
      setQuestionType(nextType);
      const nextCounts = options?.topic_format_counts?.[topic?.topic_id] || {};
      const nextCount = (options?.question_counts || [3, 4, 5]).find((value) => value <= (nextCounts[nextType] || 0));
      if (nextCount) setCount(nextCount);
    }
  }, [topicId, options?.bank_id, questionTypes.join('|'), options?.difficulties?.join('|')]);

  useEffect(() => {
    if (!countChoices.includes(count) && countChoices.length) setCount(countChoices[0]);
  }, [topicId, questionType, availableCount]);

  async function startQuiz(event) {
    event.preventDefault();
    if (!profile || !topic || !canCreate) return;
    setLoading(true); setError(''); setResult(null); setAnswers({});
    const configuration = {
      learner_id: learnerId,
      education_system: profile.education_system,
      topic_id: topic.topic_id,
      difficulty,
      question_type: questionType,
      count,
    };
    if (isSchool) {
      configuration.board_code = profile.board_code;
      configuration.grade_code = profile.grade_code;
      configuration.academic_session = profile.academic_session;
      configuration.medium_of_instruction = profile.medium_of_instruction;
    } else {
      configuration.semester = profile.semester;
      configuration.scheme_code = profile.scheme_code || '2025';
      configuration.pathway_code = profile.pathway_code;
    }
    try {
      const created = await api.createEvsQuiz(configuration);
      setQuiz(created);
    } catch (createError) {
      setError(createError.message || 'Could not create this EVS quiz.');
    } finally { setLoading(false); }
  }

  async function submitQuiz(event) {
    event.preventDefault();
    if (!quiz) return;
    setLoading(true); setError('');
    try {
      const submitted = await api.submitQuiz(quiz.quiz_id, answers);
      setResult(submitted);
    } catch (submitError) {
      setError(submitError.message || 'Could not submit your answers.');
    } finally { setLoading(false); }
  }

  function resetQuiz() { setQuiz(null); setResult(null); setAnswers({}); setError(''); }

  if (!profile) {
    return <section className="panel curriculum-empty-panel"><div className="empty-icon"><ClipboardCheck size={23} /></div><h3>Create an academic profile first</h3><p>The quiz studio uses your school or college profile to select the appropriate EVS question bank.</p><button className="button button-primary" onClick={() => onNavigate('curriculum')}>Create profile <ArrowRight size={15} /></button></section>;
  }

  return (
    <>
      <section className="page-heading-row quiz-heading-row"><div><div className="eyebrow">PRACTICE / ENVIRONMENTAL STUDIES</div><h1>EVS quiz studio</h1><p className="page-lede">Choose an environmental topic, practise, and review explanations after submitting.</p></div><div className="quiz-heading-mark"><Leaf size={22} /><span>EVS<br />PRACTICE</span></div></section>
      {error && <div className="alert alert-error"><AlertCircle size={16} />{error}<button onClick={() => setError('')} aria-label="Dismiss error"><X size={15} /></button></div>}
      {optionsLoading ? <div className="syllabus-loading"><LoaderCircle className="spin" size={19} />Loading your profile-specific EVS bank…</div> : !options?.available ? (
        <section className="panel curriculum-empty-panel"><div className="empty-icon"><AlertCircle size={23} /></div><div className="eyebrow">EVS BANK NOT IMPORTED</div><h3>No EVS quiz is available for this profile yet</h3><p>{options?.content_note || 'The selected board, class, session, medium or college profile does not yet have a question bank.'}</p><button className="button button-outline" onClick={() => onNavigate(profile.education_system === 'SCHOOL' ? 'school-curriculum' : 'college-curriculum')}>Review EVS coverage <ArrowRight size={15} /></button></section>
      ) : !quiz ? (
        <section className="quiz-setup-layout">
          <div className="panel quiz-config-panel">
            <div className="panel-heading"><div><div className="eyebrow">BUILD AN EVS SESSION</div><h3>Choose your practice</h3></div><span className="panel-index">EVS ONLY</span></div>
            <form onSubmit={startQuiz}>
              <label className="field"><span>Environmental topic</span><select value={topic?.topic_id || ''} onChange={(event) => setTopicId(event.target.value)}>{options.topics.map((item) => <option key={item.topic_id} value={item.topic_id}>{item.topic_name}</option>)}</select></label>
              <div className="form-grid two-cols">
                <label className="field"><span>Question format</span><select value={questionType} onChange={(event) => setQuestionType(event.target.value)}>{questionTypes.map((item) => <option key={item} value={item}>{item === 'Mixed' ? 'Mixed formats' : item}</option>)}</select></label>
                <label className="field"><span>Difficulty</span><select value={difficulty} onChange={(event) => setDifficulty(event.target.value)}>{options.difficulties.map((item) => <option key={item}>{item}</option>)}</select></label>
              </div>
              <div className="field count-field"><span>Number of questions</span><div className="count-options">{countChoices.map((value) => <button key={value} type="button" className={count === value ? 'count-option selected' : 'count-option'} onClick={() => setCount(value)}>{value}<small>QUESTIONS</small></button>)}</div></div>
              {topic?.chapter_title && <div className="evs-topic-chapter"><BookOpen size={14} /><span>{topic.chapter_title}</span></div>}
              <div className="availability-note available"><span className="availability-dot" />{availableCount} valid questions available for this topic and format.</div>
              <button className="button button-primary button-full quiz-start-button" type="submit" disabled={loading || !canCreate}>{loading ? <><LoaderCircle className="spin" size={16} /> Creating quiz</> : <>Create EVS quiz <ArrowRight size={16} /></>}</button>
            </form>
          </div>
          <aside className="quiz-aside"><div className="quiz-aside-art"><Leaf size={76} strokeWidth={1.05} /><span>THINK<br />GREEN.</span></div><div className="quiz-aside-copy"><div className="eyebrow">YOUR LEARNING SPACE</div><h3>{isSchool ? `${profile.board_short_name} · ${profile.level_label}` : `${profile.program_name} · ${profile.semester_label}`}</h3><p>{isSchool ? 'School practice is matched to the currently imported class EVS catalogue. Draft questions require educator review.' : profile.scheme_code === '2022' ? 'College practice is mapped to the five BCS508 modules in the VTU AIML 2022 Scheme Semester V syllabus. Questions remain drafts for educator review.' : 'College practice uses a general environmental question bank. It is not mapped to your university semester syllabus.'}</p><div className="quiz-benefit"><ShieldCheck size={15} /> Answers revealed after submission</div><div className="quiz-benefit"><ShieldCheck size={15} /> Topic-specific EVS practice</div><div className="quiz-benefit"><ShieldCheck size={15} /> Instant explanations</div></div></aside>
        </section>
      ) : !result ? (
        <section className="panel quiz-taking-panel"><div className="quiz-session-top"><div><div className="eyebrow">{quiz.topic.toUpperCase()} / EVS PRACTICE</div><h3>{quiz.topic}</h3><div className="quiz-meta-pills"><span>{quiz.difficulty}</span><span>{quiz.question_type}</span><span>{quiz.question_count} questions</span></div></div><button className="text-button" onClick={resetQuiz}><X size={15} /> Exit quiz</button></div>
          <div className="evs-catalogue-summary"><ShieldCheck size={15} /><span>{quiz.content_notice}</span></div>
          <form onSubmit={submitQuiz}><div className="question-stack">{quiz.questions.map((question, index) => <article className="question-card" key={question.question_id}><div className="question-card-top"><span className="question-index">QUESTION {String(index + 1).padStart(2, '0')} <i>/ {String(quiz.question_count).padStart(2, '0')}</i></span><span className="question-type-tag">{question.type}</span></div><div className="qb-concept-line"><span>{question.chapter_title || quiz.topic}</span><b>·</b><span>{question.concept || quiz.topic}</span></div><h4>{question.question}</h4><div className={`answer-options ${question.options.length === 2 ? 'two-options' : ''}`}>{question.options.map((option) => <button key={option} type="button" className={`answer-option ${answers[question.question_id] === option ? 'chosen' : ''}`} onClick={() => setAnswers((current) => ({ ...current, [question.question_id]: option }))}><span className="answer-radio">{answers[question.question_id] === option && <span />}</span><span>{option}</span></button>)}</div></article>)}</div><div className="quiz-submit-row"><span>{Object.keys(answers).length} of {quiz.question_count} answered</span><button className="button button-primary" type="submit" disabled={loading}>{loading ? <><LoaderCircle className="spin" size={16} /> Submitting</> : <>Submit answers <ArrowRight size={16} /></>}</button></div></form>
        </section>
      ) : <QuizResult result={result} onRestart={resetQuiz} onViewPerformance={() => onNavigate('performance')} />}
    </>
  );
}

function QuizResult({ result, onRestart, onViewPerformance }) {
  const percent = Math.round(result.accuracy * 100);
  return <section className="panel result-panel"><div className="result-hero"><div className="result-check-icon"><CheckCircle2 size={25} /></div><div className="eyebrow">EVS SESSION COMPLETE / {String(result.topic).toUpperCase()}</div><h2>{percent >= 80 ? 'Excellent work.' : percent >= 50 ? 'Good progress.' : 'Keep exploring.'}</h2><p>Review your answers to strengthen your environmental understanding.</p><div className="score-display"><strong>{result.score}<i>/{result.total}</i></strong><span>{percent}% ACCURACY</span></div><div className="score-track"><span style={{ width: `${percent}%` }} /></div></div><div className="result-review-heading"><div><div className="eyebrow">ANSWER REVIEW</div><h3>Learn from each answer</h3></div><button className="button button-outline" onClick={onRestart}><RotateCcw size={15} /> Try another quiz</button></div><div className="result-list">{result.results.map((item, index) => <article className="result-review-item" key={item.question_id}><div className="result-review-top"><span>QUESTION {String(index + 1).padStart(2, '0')}</span><span className={item.is_correct ? 'result-state correct' : 'result-state incorrect'}>{item.is_correct ? <><CheckCircle2 size={14} /> Correct</> : <><AlertCircle size={14} /> Review this one</>}</span></div><div className="qb-concept-line"><span>{item.chapter_title || result.topic}</span><b>·</b><span>{item.concept || result.topic}</span></div><h4>{item.question}</h4><div className="review-answer-grid"><div><span>YOUR ANSWER</span><strong className={item.is_correct ? 'answer-text-correct' : 'answer-text-wrong'}>{item.selected_answer || 'Not answered'}</strong></div><div><span>CORRECT ANSWER</span><strong>{item.correct_answer}</strong></div></div><p className="review-explanation">{item.explanation}</p></article>)}</div><div className="result-bottom"><span>Attempt complete · Added to your EVS performance report.</span><div className="performance-result-actions"><button className="button button-outline" onClick={onViewPerformance}>View performance <ArrowRight size={15} /></button><button className="button button-primary" onClick={onRestart}>Build another quiz</button></div></div></section>;
}
