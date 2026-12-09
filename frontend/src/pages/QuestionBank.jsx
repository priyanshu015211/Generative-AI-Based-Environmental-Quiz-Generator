import { useMemo, useState } from 'react';
import {
  AlertCircle, ArrowRight, BookMarked, CheckCircle2,
  CircleHelp, Layers3, LoaderCircle, RotateCcw, ShieldCheck, X,
} from 'lucide-react';
import { api } from '../api.js';

function QuestionBank({ options, profile, learnerId, onNavigate }) {
  const [courseCode, setCourseCode] = useState(options.courses[0]?.course_code || '');
  const [moduleNumber, setModuleNumber] = useState('all');
  const [difficulty, setDifficulty] = useState('Easy');
  const [count, setCount] = useState(3);
  const [quiz, setQuiz] = useState(null);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const selectedCourse = useMemo(
    () => options.courses.find((course) => course.course_code === courseCode) || options.courses[0],
    [options.courses, courseCode],
  );
  const selectedModule = selectedCourse?.modules.find((module) => module.module_number === Number(moduleNumber));
  const availableCounts = selectedModule?.available_counts || selectedCourse?.available_counts || [];
  const profileMatches = Boolean(
    profile && profile.semester === options.semester && profile.pathway_code === options.pathway_code,
  );
  const canStart = profileMatches && availableCounts.includes(count);

  function changeCourse(nextCode) {
    const nextCourse = options.courses.find((course) => course.course_code === nextCode);
    setCourseCode(nextCode);
    setModuleNumber('all');
    setCount(nextCourse?.available_counts?.[0] || 3);
  }

  function changeModule(value) {
    setModuleNumber(value);
    const nextModule = selectedCourse?.modules.find((module) => module.module_number === Number(value));
    setCount(nextModule?.available_counts?.[0] || selectedCourse?.available_counts?.[0] || 3);
  }

  async function startQuiz(event) {
    event?.preventDefault();
    if (!selectedCourse || !canStart) return;
    setError('');
    setLoading(true);
    setAnswers({});
    setResult(null);
    try {
      const created = await api.createCurriculumQuiz({
        learner_id: learnerId,
        course_code: courseCode,
        module_number: moduleNumber === 'all' ? null : Number(moduleNumber),
        difficulty,
        count,
      });
      setQuiz(created);
    } catch (requestError) {
      setError(requestError.message || 'Could not create this practice quiz.');
    } finally {
      setLoading(false);
    }
  }

  async function submitQuiz(event) {
    event.preventDefault();
    if (!quiz) return;
    setError('');
    setLoading(true);
    try {
      const submitted = await api.submitQuiz(quiz.quiz_id, answers);
      setResult(submitted);
    } catch (requestError) {
      setError(requestError.message || 'Could not submit your answers.');
    } finally {
      setLoading(false);
    }
  }

  function resetQuiz() {
    setQuiz(null);
    setAnswers({});
    setResult(null);
    setError('');
  }

  const pageHeading = (
    <section className="page-heading-row qb-heading-row">
      <div>
        <div className="eyebrow">LEARN / CURRICULUM-LINKED PRACTICE</div>
        <h1>Question bank</h1>
        <p className="page-lede">Choose a verified course, explore module concepts, and practise with topic-mapped questions.</p>
      </div>
      <div className="qb-heading-mark"><BookMarked size={21} /><span>STUDY<br />BY TOPIC</span></div>
    </section>
  );

  if (profile?.education_system === 'SCHOOL') {
    return (
      <>
        {pageHeading}
        <section className="panel school-content-pending">
          <div className="school-content-pending-icon"><BookMarked size={22} /></div>
          <div className="eyebrow">SCHOOL QUESTION BANK / NOT IMPORTED</div>
          <h2>{profile.board_short_name} · {profile.level_label}</h2>
          <p>The current curriculum-linked question bank contains only VTU B.E. AIML Semester IV practice drafts. EcoQuiz AI will not display those engineering questions as school content.</p>
          <p>Board-specific questions will be added after the corresponding class, subject, chapter and concept syllabus records have been verified.</p>
          <button className="button button-primary" onClick={() => onNavigate('school-curriculum')}>Review school curriculum <ArrowRight size={15} /></button>
        </section>
      </>
    );
  }

  if (quiz && !result) {
    return (
      <>
        {pageHeading}
        {error && <ErrorAlert message={error} onDismiss={() => setError('')} />}
        <section className="panel qb-session-panel">
          <div className="quiz-session-top">
            <div>
              <div className="eyebrow">{quiz.course_code} / SEMESTER {quiz.semester}</div>
              <h3>{quiz.course_title}</h3>
              <div className="quiz-meta-pills">
                <span>{quiz.module_title || 'All modules'}</span>
                <span>{quiz.difficulty} preference</span>
                <span>{quiz.question_count} questions</span>
                <span>Mixed formats</span>
              </div>
            </div>
            <button className="text-button" onClick={resetQuiz}><X size={15} /> Exit practice</button>
          </div>
          <div className="qb-session-notice"><ShieldCheck size={15} /><span>These are original EcoQuiz practice drafts mapped to syllabus topics, not official VTU examination questions.</span></div>
          <form onSubmit={submitQuiz}>
            <div className="question-stack">
              {quiz.questions.map((question, index) => (
                <article className="question-card" key={question.question_id}>
                  <div className="question-card-top">
                    <span className="question-index">QUESTION {String(index + 1).padStart(2, '0')} <i>/ {String(quiz.question_count).padStart(2, '0')}</i></span>
                    <span className="question-type-tag">{question.type}</span>
                  </div>
                  <div className="qb-concept-line"><span>{question.module_title}</span><b>·</b><span>{question.concept}</span></div>
                  <h4>{question.question}</h4>
                  <div className={`answer-options ${question.options.length === 2 ? 'two-options' : ''}`}>
                    {question.options.map((option) => (
                      <button
                        key={option}
                        type="button"
                        className={`answer-option ${answers[question.question_id] === option ? 'chosen' : ''}`}
                        onClick={() => setAnswers((current) => ({ ...current, [question.question_id]: option }))}
                      >
                        <span className="answer-radio">{answers[question.question_id] === option && <span />}</span>
                        <span>{option}</span>
                      </button>
                    ))}
                  </div>
                </article>
              ))}
            </div>
            <div className="quiz-submit-row">
              <span>{Object.keys(answers).length} of {quiz.question_count} answered</span>
              <button className="button button-primary" type="submit" disabled={loading}>
                {loading ? <><LoaderCircle className="spin" size={16} /> Submitting</> : <>Submit answers <ArrowRight size={16} /></>}
              </button>
            </div>
          </form>
        </section>
      </>
    );
  }

  if (quiz && result) {
    const percentage = Math.round(result.accuracy * 100);
    return (
      <>
        {pageHeading}
        <section className="panel qb-result-panel">
          <div className="result-hero">
            <div className="result-check-icon"><CheckCircle2 size={25} /></div>
            <div className="eyebrow">PRACTICE COMPLETE / {result.course_code}</div>
            <h2>{percentage >= 80 ? 'Strong work.' : percentage >= 50 ? 'Good progress.' : 'Keep practising.'}</h2>
            <p>{result.course_title}{result.module_title ? ` · ${result.module_title}` : ' · All modules'}</p>
            <div className="score-display"><strong>{result.score}<i>/{result.total}</i></strong><span>{percentage}% ACCURACY</span></div>
            <div className="score-track"><span style={{ width: `${percentage}%` }} /></div>
          </div>
          <div className="result-review-heading">
            <div><div className="eyebrow">CONCEPT-LEVEL REVIEW</div><h3>Review your answers</h3></div>
            <button className="button button-outline" onClick={resetQuiz}><RotateCcw size={15} /> Try another set</button>
          </div>
          <div className="result-list">
            {result.results.map((item, index) => (
              <article key={item.question_id} className="result-review-item">
                <div className="result-review-top">
                  <span>QUESTION {String(index + 1).padStart(2, '0')}</span>
                  <span className={item.is_correct ? 'result-state correct' : 'result-state incorrect'}>
                    {item.is_correct ? <><CheckCircle2 size={14} /> Correct</> : <><AlertCircle size={14} /> Review this one</>}
                  </span>
                </div>
                <div className="qb-concept-line"><span>{item.module_title}</span><b>·</b><span>{item.concept}</span></div>
                <h4>{item.question}</h4>
                <div className="review-answer-grid">
                  <div><span>YOUR ANSWER</span><strong className={item.is_correct ? 'answer-text-correct' : 'answer-text-wrong'}>{item.selected_answer || 'Not answered'}</strong></div>
                  <div><span>CORRECT ANSWER</span><strong>{item.correct_answer}</strong></div>
                </div>
                <p className="review-explanation">{item.explanation}</p>
              </article>
            ))}
          </div>
          <div className="qb-result-footer">
            <p><ShieldCheck size={14} /> This attempt has been added to your in-memory course and concept report.</p>
            <div className="performance-result-actions">
              <button className="button button-outline" onClick={() => onNavigate('performance')}>View performance <ArrowRight size={15} /></button>
              <button className="button button-primary" onClick={resetQuiz}>Build another quiz</button>
            </div>
          </div>
          <div className="qb-draft-warning">Question content is draft practice material and should be educator-reviewed before use as formal assessment.</div>
        </section>
      </>
    );
  }

  return (
    <>
      {pageHeading}
      {error && <ErrorAlert message={error} onDismiss={() => setError('')} />}
      <div className="qb-trust-strip">
        <div className="qb-trust-icon"><ShieldCheck size={17} /></div>
        <div><strong>Mapped to the verified Semester IV syllabus</strong><span>{options.question_count} original practice questions across {options.course_count} courses and {options.courses.reduce((sum, item) => sum + item.module_count, 0)} modules.</span></div>
        <span className="qb-review-tag">DRAFT · REVIEW REQUIRED</span>
      </div>

      {!profileMatches && (
        <div className="alert alert-error qb-profile-warning">
          <AlertCircle size={17} />
          <div>
            <strong>{profile ? `Your profile is set to Semester ${profile.semester}.` : 'Set up your academic profile first.'}</strong>
            <span>This question bank currently covers Semester {options.semester} and the {options.pathway_code} pathway only.</span>
          </div>
          <button className="button button-outline" onClick={() => onNavigate('curriculum')}>Update profile <ArrowRight size={14} /></button>
        </div>
      )}

      <section className="qb-workspace">
        <aside className="panel qb-course-panel">
          <div className="panel-heading"><div><div className="eyebrow">AVAILABLE COURSES</div><h3>Choose a subject</h3></div><span className="panel-index">{options.course_count} COURSES</span></div>
          <div className="qb-course-list">
            {options.courses.map((course) => (
              <button key={course.course_code} className={`qb-course-choice ${courseCode === course.course_code ? 'active' : ''}`} onClick={() => changeCourse(course.course_code)}>
                <span className="qb-course-code">{course.course_code}</span>
                <strong>{course.course_title}</strong>
                <small>{course.question_count} questions · {course.module_count} modules</small>
              </button>
            ))}
          </div>
        </aside>

        <section className="qb-main-column">
          {selectedCourse && (
            <>
              <div className="panel qb-course-overview">
                <div className="qb-course-overline"><span>VTU · B.E. AIML · 2025 SCHEME</span><span>SEMESTER {selectedCourse.semester}</span></div>
                <div className="qb-course-title-row"><div><div className="eyebrow">{selectedCourse.course_code}</div><h2>{selectedCourse.course_title}</h2></div><div className="qb-course-icon"><BookMarked size={20} /></div></div>
                <div className="qb-course-stats"><span><strong>{selectedCourse.question_count}</strong> mapped questions</span><span><strong>{selectedCourse.module_count}</strong> modules</span><span><strong>3</strong> questions per module</span></div>
              </div>

              <div className="panel qb-module-panel">
                <div className="panel-heading"><div><div className="eyebrow">EXPLORE CONTENT</div><h3>Modules and concepts</h3></div><span className="panel-index">TOPIC-MAPPED</span></div>
                <button className={`qb-all-modules ${moduleNumber === 'all' ? 'active' : ''}`} onClick={() => changeModule('all')}>
                  <span className="qb-module-icon"><Layers3 size={17} /></span>
                  <span><strong>All modules</strong><small>Build a mixed quiz across this subject</small></span>
                  <b>{selectedCourse.question_count} Qs</b>
                </button>
                <div className="qb-module-list">
                  {selectedCourse.modules.map((module) => (
                    <button key={module.module_number} className={`qb-module-choice ${Number(moduleNumber) === module.module_number ? 'active' : ''}`} onClick={() => changeModule(String(module.module_number))}>
                      <span className="qb-module-number">{String(module.module_number).padStart(2, '0')}</span>
                      <span className="qb-module-copy"><strong>{module.module_title}</strong><small>{module.concepts.length} syllabus concepts · {module.question_count} questions</small><span className="qb-concept-pills">{module.concepts.map((concept) => <i key={concept.name}>{concept.name}</i>)}</span></span>
                      <ArrowRight size={15} />
                    </button>
                  ))}
                </div>
              </div>

              <div className="panel qb-builder-panel">
                <div className="panel-heading"><div><div className="eyebrow">BUILD A PRACTICE SET</div><h3>{selectedModule ? `Module ${selectedModule.module_number}` : 'Subject practice'}</h3></div><span className="panel-index">MIXED FORMATS</span></div>
                <form className="qb-builder-form" onSubmit={startQuiz}>
                  <label className="field"><span>Practice scope</span><select value={moduleNumber} onChange={(event) => changeModule(event.target.value)}><option value="all">All modules</option>{selectedCourse.modules.map((module) => <option value={module.module_number} key={module.module_number}>Module {module.module_number} — {module.module_title}</option>)}</select></label>
                  <div className="form-grid two-cols">
                    <label className="field"><span>Difficulty preference</span><select value={difficulty} onChange={(event) => setDifficulty(event.target.value)}><option>Easy</option><option>Medium</option><option>Hard</option></select></label>
                    <label className="field"><span>Question count</span><select value={count} onChange={(event) => setCount(Number(event.target.value))}>{availableCounts.map((item) => <option value={item} key={item}>{item} questions</option>)}</select></label>
                  </div>
                  <div className="qb-mixed-note"><CircleHelp size={15} /><span>Each set mixes MCQ, True/False and scenario-based questions. Questions at your preferred difficulty are selected first; other levels fill the remaining places.</span></div>
                  <button className="button button-primary button-full" type="submit" disabled={!canStart || loading || !availableCounts.length}>
                    {loading ? <><LoaderCircle className="spin" size={16} /> Preparing questions</> : <>Start practice <ArrowRight size={16} /></>}
                  </button>
                </form>
              </div>
            </>
          )}
        </section>
      </section>
      <div className="qb-source-note"><ShieldCheck size={15} /><span>{options.content_notice}</span></div>
    </>
  );
}

function ErrorAlert({ message, onDismiss }) {
  return <div className="alert alert-error"><AlertCircle size={17} />{message}<button onClick={onDismiss} aria-label="Dismiss error"><X size={15} /></button></div>;
}

export default QuestionBank;
