import { useEffect, useRef, useState } from 'react';
import { AlertCircle, ArrowRight, Bot, ExternalLink, LoaderCircle, MessageCircle, Send, Sparkles } from 'lucide-react';
import { api, buildEvsProfileContext } from '../api.js';

export default function EVSTutor({ profile, evsOptions, learnerId, aiStatus, initialTopicId, onNavigate }) {
  const [topicId, setTopicId] = useState('');
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [value, setValue] = useState('');
  const [sources, setSources] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const bottomRef = useRef(null);
  useEffect(() => {
    if (evsOptions?.topics?.length && !evsOptions.topics.some((item) => item.topic_id === topicId)) setTopicId(evsOptions.topics.find((item) => item.topic_id === initialTopicId)?.topic_id || evsOptions.topics[0].topic_id);
  }, [evsOptions, topicId, initialTopicId]);
  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }); }, [messages, loading]);

  function changeTopic(next) { setTopicId(next); setSessionId(null); setMessages([]); setSources([]); setError(''); }
  async function send(event) {
    event.preventDefault();
    const prompt = value.trim();
    if (!prompt || loading || !topicId) return;
    setValue(''); setError('');
    const pending = [...messages, { role: 'user', content: prompt }];
    setMessages(pending); setLoading(true);
    try {
      const context = buildEvsProfileContext(profile, topicId, learnerId);
      const response = await api.tutorChat({ ...context, session_id: sessionId, message: prompt });
      setSessionId(response.session_id); setSources(response.sources || []);
      setMessages([...pending, { role: 'assistant', content: response.answer }]);
    } catch (sendError) { setError(sendError.message || 'The EVS tutor could not respond.'); }
    finally { setLoading(false); }
  }
  if (!profile) return <section className="panel curriculum-empty-panel"><h3>Create an academic profile first</h3><p>The tutor needs your learner stage and a verified EVS topic.</p><button className="button button-primary" onClick={() => onNavigate('curriculum')}>Create profile <ArrowRight size={15}/></button></section>;
  return <>
    <section className="page-heading-row"><div><div className="eyebrow">AI LEARNING / ENVIRONMENTAL STUDIES</div><h1>EVS learning tutor</h1><p className="page-lede">Ask questions about a selected environmental topic. Replies are adapted to the learner stage and available source context.</p></div><div className="quiz-heading-mark"><Bot size={22}/><span>EVS<br/>TUTOR</span></div></section>
    {!aiStatus?.tutor_configured && <div className="alert alert-warning"><AlertCircle size={17}/><span>AI tutor is not configured. Add <code>OPENAI_API_KEY</code> to the backend <code>.env</code> file and restart FastAPI.</span></div>}
    {error && <div className="alert alert-error"><AlertCircle size={16}/>{error}</div>}
    {!evsOptions?.available ? <section className="panel curriculum-empty-panel"><h3>No verified EVS topic is available</h3><p>The tutor stays disabled until the selected profile has an imported EVS topic catalogue.</p></section> : <section className="panel tutor-panel">
      <div className="tutor-toolbar"><label className="field"><span>Current EVS topic</span><select value={topicId} onChange={(event) => changeTopic(event.target.value)}>{evsOptions.topics.map((topic) => <option key={topic.topic_id} value={topic.topic_id}>{topic.topic_name}</option>)}</select></label><div className="tutor-level"><Sparkles size={15}/>{evsOptions.learner_stage || (profile.education_system === 'SCHOOL' ? profile.stage_label : 'College')} learning level</div></div>
      <div className="tutor-messages">{!messages.length && <div className="tutor-welcome"><div className="round-icon"><MessageCircle size={20}/></div><h3>What would you like to understand?</h3><p>Ask about this topic, request an example, or ask the tutor to explain a difficult concept in simpler language.</p><div className="tutor-prompts">{['Explain this topic with a simple example.', 'Why is this environmental issue important?', 'Give me one practical activity about this topic.'].map((prompt) => <button key={prompt} onClick={() => setValue(prompt)}>{prompt} <ArrowRight size={13}/></button>)}</div></div>}
        {messages.map((message, index) => <article className={`tutor-message ${message.role}`} key={`${message.role}-${index}`}><div className="tutor-message-icon">{message.role === 'assistant' ? <Bot size={16}/> : 'You'}</div><div className="tutor-message-body"><span>{message.role === 'assistant' ? 'ECOQUIZ EVS TUTOR' : 'YOUR QUESTION'}</span><p>{message.content}</p></div></article>)}
        {loading && <div className="tutor-message assistant"><div className="tutor-message-icon"><Bot size={16}/></div><div className="tutor-message-body"><span>ECOQUIZ EVS TUTOR</span><p><LoaderCircle className="spin" size={15}/> Thinking through your question…</p></div></div>}
        <div ref={bottomRef}/>
      </div>
      <form className="tutor-composer" onSubmit={send}><textarea rows="2" maxLength="1200" value={value} onChange={(event) => setValue(event.target.value)} placeholder="Ask an environmental question…" disabled={loading || !aiStatus?.tutor_configured}/><button className="button button-primary" type="submit" disabled={loading || !value.trim() || !aiStatus?.tutor_configured}><Send size={16}/> Send</button></form>
      <div className="tutor-footer"><span>Keep messages under 1,200 characters. Do not share names, addresses, phone numbers, school identifiers or other personal details. Tutor chats are temporary and not saved to an account.</span>{sources.length > 0 && <div className="tutor-source-list">{sources.map((source) => <a href={source.source_url} target="_blank" rel="noreferrer" key={source.source_id || source.source_url}>{source.source_title} <ExternalLink size={12}/></a>)}</div>}</div>
    </section>}
  </>;
}
