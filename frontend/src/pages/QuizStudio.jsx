import { useState } from 'react';
import { AlertCircle, ArrowRight, ArrowUpRight, Check, CheckCircle2, Clock3, ClipboardCheck, Leaf, LoaderCircle, RotateCcw, Sparkles, X } from 'lucide-react';
import { api } from '../api.js';

function QuizStudio({ options, learnerId, profile, onNavigate }) {
  const [topic, setTopic] = useState(options.topics[0] || 'Climate Change');
  const [difficulty, setDifficulty] = useState('Easy');
  const [questionType, setQuestionType] = useState('MCQ');
  const [count, setCount] = useState(3);
  const [quiz, setQuiz] = useState(null);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const availableCount = options.topic_format_counts?.[topic]?.[questionType] || 0;
  const canCreate = availableCount >= count;

  async function startQuiz(event) {
    event?.preventDefault();
    setError(''); setLoading(true); setResult(null); setAnswers({});
    try {
      const created = await api.createQuiz({ learner_id: learnerId, topic, difficulty, question_type: questionType, count });
      setQuiz(created);
    } catch (createError) {
      setError(createError.message || 'Could not create quiz.');
    } finally { setLoading(false); }
  }

  async function submitQuiz(event) {
    event.preventDefault();
    if (!quiz) return;
    setError(''); setLoading(true);
    try {
      const response = await api.submitQuiz(quiz.quiz_id, answers);
      setResult(response);
    } catch (submitError) {
      setError(submitError.message || 'Could not submit quiz.');
    } finally { setLoading(false); }
  }

  function resetQuiz() {
    setQuiz(null); setResult(null); setAnswers({}); setError('');
  }

  return (
    <>
      <section className="page-heading-row quiz-heading-row">
        <div><div className="eyebrow">PRACTICE / ENVIRONMENTAL KNOWLEDGE</div><h1>Quiz studio</h1><p className="page-lede">Short practice sessions, clear explanations, and feedback after every attempt.</p></div>
        <div className="quiz-heading-mark"><ClipboardCheck size={22} /><span>FOCUS<br />SESSION</span></div>
      </section>

      {error && <div className="alert alert-error"><AlertCircle size={17} />{error}<button onClick={() => setError('')}><X size={15} /></button></div>}
      {profile?.education_system === 'SCHOOL' && (
        <div className="school-open-practice-note"><AlertCircle size={16} /><span>This is a general environmental practice bank, not yet matched to {profile.board_short_name} {profile.level_label} or its prescribed syllabus. Board- and class-aligned assessments will be added after curriculum verification.</span></div>
      )}

      {!quiz ? (
        <section className="quiz-setup-layout">
          <div className="panel quiz-config-panel">
            <div className="panel-heading"><div><div className="eyebrow">BUILD A SESSION</div><h3>Make it yours</h3></div><span className="panel-index">01 / SETUP</span></div>
            <form onSubmit={startQuiz}>
              <label className="field"><span>Environmental topic</span><select value={topic} onChange={(event) => setTopic(event.target.value)}>{options.topics.map((item) => <option key={item}>{item}</option>)}</select></label>
              <div className="form-grid two-cols">
                <label className="field"><span>Question format</span><select value={questionType} onChange={(event) => setQuestionType(event.target.value)}>{options.question_types.map((item) => <option key={item}>{item}</option>)}</select></label>
                <label className="field"><span>Starting difficulty</span><select value={difficulty} onChange={(event) => setDifficulty(event.target.value)}>{options.difficulties.map((item) => <option key={item}>{item}</option>)}</select></label>
              </div>
              <div className="field count-field"><span>Number of questions</span><div className="count-options">{options.question_counts.map((item) => <button type="button" key={item} className={count === item ? 'count-option selected' : 'count-option'} onClick={() => setCount(item)}>{item}<small>QUESTIONS</small></button>)}</div></div>
              <div className={`availability-note ${canCreate ? 'available' : 'unavailable'}`}><span className="availability-dot" />{canCreate ? `${availableCount} valid questions available for this topic and format.` : `Only ${availableCount} questions available. Choose a smaller session or another format.`}</div>
              <button className="button button-primary button-full quiz-start-button" type="submit" disabled={loading || !canCreate}>{loading ? <><LoaderCircle className="spin" size={16} /> Creating quiz</> : <>Create my quiz <ArrowRight size={16} /></>}</button>
            </form>
          </div>
          <aside className="quiz-aside">
            <div className="quiz-aside-art"><div className="quiz-aside-circle circle-a" /><div className="quiz-aside-circle circle-b" /><Leaf size={76} strokeWidth={1.05} /><span>THINK<br />GREEN.</span></div>
            <div className="quiz-aside-copy"><div className="eyebrow">A QUICK REMINDER</div><h3>Curiosity is a good place to start.</h3><p>Take your time with each question. After submitting, review the correct answer and its explanation.</p><div className="quiz-benefit"><Check size={15} /> No sign-in required</div><div className="quiz-benefit"><Check size={15} /> Instant answer review</div><div className="quiz-benefit"><Check size={15} /> 3, 4, or 5 questions</div></div>
          </aside>
        </section>
      ) : !result ? (
        <section className="panel quiz-taking-panel">
          <div className="quiz-session-top"><div><div className="eyebrow">{quiz.topic.toUpperCase()} / PRACTICE SESSION</div><h3>{quiz.topic}</h3><div className="quiz-meta-pills"><span>{quiz.difficulty}</span><span>{quiz.question_type}</span><span>{quiz.question_count} questions</span></div></div><button className="text-button" onClick={resetQuiz}><X size={15} /> Exit quiz</button></div>
          <form onSubmit={submitQuiz}>
            <div className="question-stack">
              {quiz.questions.map((question, index) => (
                <article className="question-card" key={question.question_id}>
                  <div className="question-card-top"><span className="question-index">QUESTION {String(index + 1).padStart(2, '0')} <i>/ {String(quiz.question_count).padStart(2, '0')}</i></span><span className="question-type-tag">{question.type}</span></div>
                  <h4>{question.question}</h4>
                  <div className={`answer-options ${question.options.length === 2 ? 'two-options' : ''}`}>
                    {question.options.map((option) => <button key={option} type="button" className={`answer-option ${answers[question.question_id] === option ? 'chosen' : ''}`} onClick={() => setAnswers((current) => ({ ...current, [question.question_id]: option }))}><span className="answer-radio">{answers[question.question_id] === option && <span />}</span><span>{option}</span></button>)}
                  </div>
                </article>
              ))}
            </div>
            <div className="quiz-submit-row"><span>{Object.keys(answers).length} of {quiz.question_count} answered</span><button className="button button-primary" type="submit" disabled={loading}>{loading ? <><LoaderCircle className="spin" size={16} /> Submitting</> : <>Submit answers <ArrowRight size={16} /></>}</button></div>
          </form>
        </section>
      ) : (
        <QuizResult result={result} onRestart={resetQuiz} onViewPerformance={() => onNavigate('performance')} />
      )}
      <div className="coverage-note"><AlertCircle size={16} /><span>{options.content_note}</span></div>
    </>
  );
}

function QuizResult({ result, onRestart, onViewPerformance }) {
  const percentage = Math.round(result.accuracy * 100);
  const heading = percentage >= 80 ? 'Excellent work.' : percentage >= 50 ? 'Good progress.' : 'Keep exploring.';
  const subheading = percentage >= 80 ? 'You have a strong grasp of this set.' : percentage >= 50 ? 'Review the explanations to strengthen your understanding.' : 'Use the answer review to build your understanding, one concept at a time.';
  return (
    <section className="panel result-panel">
      <div className="result-hero">
        <div className="result-check-icon"><CheckCircle2 size={25} /></div>
        <div className="eyebrow">SESSION COMPLETE / {result.topic.toUpperCase()}</div>
        <h2>{heading}</h2><p>{subheading}</p>
        <div className="score-display"><strong>{result.score}<i>/{result.total}</i></strong><span>{percentage}% ACCURACY</span></div>
        <div className="score-track"><span style={{ width: `${percentage}%` }} /></div>
      </div>
      <div className="result-review-heading"><div><div className="eyebrow">LEARN FROM EACH ANSWER</div><h3>Review your answers</h3></div><button className="button button-outline" onClick={onRestart}><RotateCcw size={15} /> Try another quiz</button></div>
      <div className="result-list">
        {result.results.map((item, index) => (
          <article key={item.question_id} className="result-review-item">
            <div className="result-review-top"><span>QUESTION {String(index + 1).padStart(2, '0')}</span><span className={item.is_correct ? 'result-state correct' : 'result-state incorrect'}>{item.is_correct ? <><CheckCircle2 size={14} /> Correct</> : <><AlertCircle size={14} /> Review this one</>}</span></div>
            <h4>{item.question}</h4>
            <div className="review-answer-grid"><div><span>YOUR ANSWER</span><strong className={item.is_correct ? 'answer-text-correct' : 'answer-text-wrong'}>{item.selected_answer || 'Not answered'}</strong></div><div><span>CORRECT ANSWER</span><strong>{item.correct_answer}</strong></div></div>
            <p className="review-explanation">{item.explanation}</p>
          </article>
        ))}
      </div>
      <div className="result-bottom"><span>Attempt complete · Added to your in-memory overall practice report.</span><div className="performance-result-actions"><button className="button button-outline" onClick={onViewPerformance}>View performance <ArrowRight size={15} /></button><button className="button button-primary" onClick={onRestart}>Build another quiz</button></div></div>
    </section>
  );
}

export default QuizStudio;
