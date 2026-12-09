import { useEffect, useState } from 'react';
import { AlertCircle, ExternalLink, LoaderCircle, PlayCircle, Search, ShieldCheck, Sparkles } from 'lucide-react';
import { api, buildEvsProfileContext } from '../api.js';

export default function LearningVideos({ profile, evsOptions, initialTopicId, onNavigate }) {
  const [topicId, setTopicId] = useState(initialTopicId || '');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (evsOptions?.topics?.length && !evsOptions.topics.some((item) => item.topic_id === topicId)) {
      setTopicId(evsOptions.topics[0].topic_id);
    }
  }, [evsOptions, topicId]);

  async function search(event) {
    event.preventDefault();
    if (!profile || !topicId) return;
    setLoading(true);
    setError('');
    setResult(null);
    try {
      setResult(await api.videoRecommendations(buildEvsProfileContext(profile, topicId)));
    } catch (searchError) {
      setError(searchError.message || 'Could not prepare a YouTube search for this EVS topic.');
    } finally {
      setLoading(false);
    }
  }

  if (!profile) {
    return <section className="panel curriculum-empty-panel"><h3>Create an academic profile first</h3><p>Learning searches are tailored to the EVS topics available for your profile.</p><button className="button button-primary" onClick={() => onNavigate('curriculum')}>Create profile</button></section>;
  }

  return <>
    <section className="page-heading-row">
      <div><div className="eyebrow">LEARNING LIBRARY / VIDEO RESOURCES</div><h1>EVS learning videos</h1><p className="page-lede">Gemini prepares an age-aware search phrase and opens matching YouTube results. EcoQuiz does not claim to verify or endorse individual videos.</p></div>
      <div className="quiz-heading-mark"><PlayCircle size={22}/><span>VIDEO<br/>LIBRARY</span></div>
    </section>

    {!evsOptions?.available ? <section className="panel curriculum-empty-panel"><h3>No verified EVS topics available</h3><p>Video search requires a topic from the selected profile's imported EVS catalogue.</p></section> : <>
      <form className="panel video-search-panel" onSubmit={search}>
        <label className="field"><span>Choose an EVS topic</span><select value={topicId} onChange={(event) => { setTopicId(event.target.value); setResult(null); }}><option value="" disabled>Select a topic</option>{evsOptions.topics.map((topic) => <option key={topic.topic_id} value={topic.topic_id}>{topic.topic_name}</option>)}</select></label>
        <button className="button button-primary" type="submit" disabled={loading || !topicId}>{loading ? <LoaderCircle className="spin" size={16}/> : <Search size={16}/>} Find videos</button>
      </form>

      <div className="video-safety-note"><ShieldCheck size={16}/><span>No YouTube Data API key is needed. Gemini can tailor the search phrase to the learner's level; YouTube supplies the live results. A parent or educator should review every video before recommending it to a child.</span></div>
      {error && <div className="alert alert-error"><AlertCircle size={16}/>{error}</div>}

      {result && <>
        <div className="video-results-heading"><div><div className="eyebrow">SUGGESTED YOUTUBE SEARCH</div><h3>{result.topic}</h3></div><span>{result.query_source === 'GEMINI' ? 'Gemini generated' : 'Standard search phrase'}</span></div>
        <section className="panel video-query-result">
          <div className="video-query-source"><Sparkles size={17}/><span>{result.query_source === 'GEMINI' ? 'Age-aware phrase generated with Gemini' : 'Age-aware template phrase'}</span></div>
          <h3>{result.search_query}</h3>
          <p>{result.message}</p>
          <a className="button button-primary" href={result.search_url} target="_blank" rel="noopener noreferrer"><PlayCircle size={16}/> Open YouTube search <ExternalLink size={14}/></a>
          <div className="video-query-disclaimer">YouTube search results can change and may include content that is inaccurate, unsuitable or promotional. Review the video and channel before assigning it to students.</div>
        </section>
      </>}
    </>}
  </>;
}
