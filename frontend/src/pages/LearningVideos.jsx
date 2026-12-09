import { useEffect, useState } from 'react';
import { AlertCircle, ExternalLink, LoaderCircle, PlayCircle, Search, ShieldCheck } from 'lucide-react';
import { api, buildEvsProfileContext } from '../api.js';

export default function LearningVideos({ profile, evsOptions, learnerId, initialTopicId, onNavigate }) {
  const [topicId, setTopicId] = useState(initialTopicId || '');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => {
    if (evsOptions?.topics?.length && !evsOptions.topics.some((item) => item.topic_id === topicId)) setTopicId(evsOptions.topics[0].topic_id);
  }, [evsOptions, topicId]);
  async function search(event) {
    event.preventDefault();
    if (!profile || !topicId) return;
    setLoading(true); setError(''); setResult(null);
    try { setResult(await api.videoRecommendations(buildEvsProfileContext(profile, topicId, learnerId))); }
    catch (searchError) { setError(searchError.message || 'Could not load learning videos.'); }
    finally { setLoading(false); }
  }
  if (!profile) return <section className="panel curriculum-empty-panel"><h3>Create an academic profile first</h3><p>Learning videos are selected from the EVS topics available for your profile.</p><button className="button button-primary" onClick={() => onNavigate('curriculum')}>Create profile</button></section>;
  return <>
    <section className="page-heading-row"><div><div className="eyebrow">LEARNING LIBRARY / VIDEO RESOURCES</div><h1>EVS learning videos</h1><p className="page-lede">Find topic-related educational videos. Results are not automatically endorsed; review videos before assigning them to children.</p></div><div className="quiz-heading-mark"><PlayCircle size={22}/><span>VIDEO<br/>LIBRARY</span></div></section>
    {!evsOptions?.available ? <section className="panel curriculum-empty-panel"><h3>No verified EVS topics available</h3><p>Video search requires a topic from the selected profile's imported EVS catalogue.</p></section> : <>
      <form className="panel video-search-panel" onSubmit={search}><label className="field"><span>Choose an EVS topic</span><select value={topicId} onChange={(event) => { setTopicId(event.target.value); setResult(null); }}>{evsOptions.topics.map((topic) => <option key={topic.topic_id} value={topic.topic_id}>{topic.topic_name}</option>)}</select></label><button className="button button-primary" type="submit" disabled={loading || !topicId}>{loading ? <LoaderCircle className="spin" size={16}/> : <Search size={16}/>} Find videos</button></form>
      <div className="video-safety-note"><ShieldCheck size={16}/><span>Searches use YouTube strict safe-search and India region settings. This is a discovery filter, not a guarantee that every result is age-appropriate.</span></div>
      {error && <div className="alert alert-error"><AlertCircle size={16}/>{error}</div>}
      {result && <>
        <div className="video-results-heading"><div><div className="eyebrow">VIDEO RESULTS</div><h3>{result.topic}</h3></div><span>{result.videos?.length || 0} results</span></div>
        {result.message && <div className="performance-storage-note">{result.message}</div>}
        {result.videos?.length ? <div className="video-grid">{result.videos.map((video) => <article className="panel video-card" key={video.video_id}><a href={video.video_url} target="_blank" rel="noreferrer" className="video-thumbnail-link"><img src={video.thumbnail_url} alt={`Thumbnail for ${video.title}`} loading="lazy"/><span><PlayCircle size={28}/></span></a><div className="video-card-copy"><h4>{video.title}</h4><p>{video.channel_title}</p><span>{video.published_at ? new Date(video.published_at).toLocaleDateString() : 'Date unavailable'}</span><a href={video.video_url} target="_blank" rel="noreferrer" className="video-open-link">Open on YouTube <ExternalLink size={13}/></a></div></article>)}</div> : result.fallback_search_url && <div className="panel curriculum-empty-panel"><h3>No API results to show</h3><p>Use the YouTube search page as a fallback, then review the content before recommending it.</p><a className="button button-outline" href={result.fallback_search_url} target="_blank" rel="noreferrer">Search this EVS topic on YouTube <ExternalLink size={14}/></a></div>}
      </>}
    </>}
  </>;
}
