import { useEffect, useState } from 'react';
import { AlertCircle, ArrowRight, CheckCircle2, Download, FileCheck2, LoaderCircle, RefreshCw, Sparkles, XCircle } from 'lucide-react';
import { api, buildEvsProfileContext } from '../api.js';

export default function AIQuestionGenerator({ profile, evsOptions, learnerId, aiStatus, onNavigate }) {
  const [topicId, setTopicId] = useState('');
  const [difficulty, setDifficulty] = useState('Easy');
  const [questionType, setQuestionType] = useState('Mixed');
  const [count, setCount] = useState(3);
  const [drafts, setDrafts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    const first = evsOptions?.topics?.find((item) => item.topic_id === topicId) || evsOptions?.topics?.[0];
    if (first && !topicId) setTopicId(first.topic_id);
    if (evsOptions?.difficulties?.length && !evsOptions.difficulties.includes(difficulty)) setDifficulty(evsOptions.difficulties[0]);
  }, [evsOptions, topicId, difficulty]);

  async function loadDrafts() {
    if (!learnerId) return;
    try { setDrafts((await api.listQuestionDrafts(learnerId)).drafts || []); }
    catch (loadError) { setError(loadError.message || 'Could not load saved AI drafts.'); }
  }
  useEffect(() => { loadDrafts(); }, [learnerId]);

  async function generate(event) {
    event.preventDefault();
    setLoading(true); setError(''); setNotice('');
    try {
      const context = buildEvsProfileContext(profile, topicId, learnerId);
      const response = await api.generateEvsQuestions({ ...context, difficulty, question_type: questionType, count });
      setNotice(response.review_notice || 'Draft questions generated.');
      await loadDrafts();
    } catch (generateError) { setError(generateError.message || 'Could not generate EVS questions.'); }
    finally { setLoading(false); }
  }

  function downloadDraft(draft) {
    const exportPayload = {
      ...draft,
      export_notice: 'AI-generated EVS practice draft. It is not approved for student assessment until an authorised educator reviews it.',
      active_question_bank_updated: false,
    };
    const blob = new Blob([JSON.stringify(exportPayload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `ecoquiz-evs-draft-${draft.draft_id}.json`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  }


  const selectedTopic = evsOptions?.topics?.find((item) => item.topic_id === topicId);
  if (!profile) return <section className="panel curriculum-empty-panel"><h3>Create an academic profile first</h3><p>AI question generation is scoped to your saved school or college EVS profile.</p><button className="button button-primary" onClick={() => onNavigate('curriculum')}>Create profile <ArrowRight size={15} /></button></section>;

  return <>
    <section className="page-heading-row"><div><div className="eyebrow">AI STUDIO / EVS CONTENT</div><h1>AI question generator</h1><p className="page-lede">Create new topic-grounded EVS practice questions. Every generated item stays in a separate review queue.</p></div><div className="quiz-heading-mark"><Sparkles size={22} /><span>AI<br/>DRAFTS</span></div></section>
    {!aiStatus?.question_generation_configured && <div className="alert alert-warning"><AlertCircle size={17}/><span>AI generation is not configured. Add <code>OPENAI_API_KEY</code> to your backend <code>.env</code> file, set <code>OPENAI_MODEL</code> if needed, and restart FastAPI.</span></div>}
    {!aiStatus?.educator_review_configured && <div className="alert alert-warning"><AlertCircle size={17}/><span>The protected educator review API is not configured. Add a strong backend-only <code>EDUCATOR_REVIEW_TOKEN</code> before using this review workflow.</span></div>}
    {error && <div className="alert alert-error"><AlertCircle size={16}/><span>{error}</span><button onClick={() => setError('')} aria-label="Dismiss error"><XCircle size={15}/></button></div>}
    {notice && <div className="alert alert-success"><CheckCircle2 size={16}/><span>{notice}</span></div>}
    <div className="ai-layout">
      <section className="panel ai-config-panel"><div className="panel-heading"><div><div className="eyebrow">GROUND THE GENERATION</div><h3>Question settings</h3></div><span className="panel-index">EVS ONLY</span></div>
        {!evsOptions?.available ? <p className="performance-muted">No source-verified EVS bank is available for this profile yet. AI generation is limited to imported topics.</p> : <form onSubmit={generate} className="ai-form">
          <label className="field"><span>Environmental topic</span><select value={topicId} onChange={(event) => setTopicId(event.target.value)}>{evsOptions.topics.map((item) => <option value={item.topic_id} key={item.topic_id}>{item.topic_name}</option>)}</select></label>
          <div className="form-grid two-cols">
            <label className="field"><span>Difficulty</span><select value={difficulty} onChange={(event) => setDifficulty(event.target.value)}>{(evsOptions.difficulties || ['Easy']).map((value) => <option key={value}>{value}</option>)}</select></label>
            <label className="field"><span>Question format</span><select value={questionType} onChange={(event) => setQuestionType(event.target.value)}>{['Mixed', 'MCQ', 'True/False', 'Scenario-based'].map((value) => <option value={value} key={value}>{value === 'Mixed' ? 'Mixed formats' : value}</option>)}</select></label>
          </div>
          <label className="field"><span>Questions to generate</span><select value={count} onChange={(event) => setCount(Number(event.target.value))}>{[3, 4, 5].map((value) => <option value={value} key={value}>{value} questions</option>)}</select></label>
          <div className="ai-context-box"><strong>{selectedTopic?.topic_name || 'Selected EVS topic'}</strong><p>{selectedTopic?.topic_description || selectedTopic?.alignment_note || 'Questions will be constrained to this profile topic and its available curriculum metadata.'}</p><small>{selectedTopic?.concepts?.length || 0} mapped concepts · educator review required</small></div>
          <div className="video-safety-note"><AlertCircle size={15}/><span>Generation uses topic and curriculum metadata plus source references; it does not read full textbooks. Do not add student names or personal information to prompts.</span></div>
          <button className="button button-primary button-full" type="submit" disabled={loading || !aiStatus?.question_generation_configured || !evsOptions?.available}>{loading ? <><LoaderCircle size={16} className="spin"/>Generating…</> : <><Sparkles size={16}/>Generate draft questions</>}</button>
        </form>}
      </section>
      <section className="panel ai-review-panel"><div className="panel-heading"><div><div className="eyebrow">LOCAL REVIEW QUEUE</div><h3>Generated drafts</h3></div><button className="icon-button" onClick={loadDrafts} title="Refresh drafts"><RefreshCw size={16}/></button></div>
        <div className="ai-review-warning"><FileCheck2 size={17}/><span>These are unapproved AI drafts. Learners cannot approve them. An authorised educator must review the exported JSON before any controlled manual import into the active bank.</span></div>
        {!drafts.length ? <div className="performance-inline-empty"><Sparkles size={18}/><div><strong>No generated drafts yet.</strong><span>Generate questions when the AI provider is configured. Drafts are stored in a local JSON file.</span></div></div> : <div className="ai-draft-list">{drafts.map((draft) => <article className="ai-draft-card" key={draft.draft_id}><div className="ai-draft-meta"><span>{draft.topic?.topic_name || draft.topic?.topic || 'EVS topic'}</span><b>{draft.status.replaceAll('_', ' ')}</b></div><div className="ai-draft-meta-sub">{draft.profile_scope?.board_code || draft.profile_scope?.course_code || 'EVS'} · {draft.generation?.difficulty} · {new Date(draft.created_at).toLocaleString()}</div><button className="button button-outline" onClick={() => downloadDraft(draft)}><Download size={14}/>Download draft for educator review</button>
          {draft.questions?.map((question, index) => <div className="ai-draft-question" key={question.question_id}><div className="ai-question-number">QUESTION {index + 1} · {question.type} · {question.difficulty}</div><h4>{question.question}</h4>{question.options?.length > 0 && <ol type="A">{question.options.map((option) => <li key={option}>{option}</li>)}</ol>}<p><strong>Answer:</strong> {question.answer}</p><p>{question.explanation}</p><div className="ai-draft-review-actions"><span>{question.review_status.replaceAll('_', ' ')}</span><span className="draft-review-note">Educator review required</span></div></div>)}
        </article>)}</div>}
      </section>
    </div>
  </>;
}
