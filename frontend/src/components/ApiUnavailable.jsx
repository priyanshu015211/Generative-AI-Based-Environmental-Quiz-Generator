import { AlertCircle, RotateCcw } from 'lucide-react';

function ApiUnavailable({ onRetry }) {
  return (
    <div className="empty-state api-empty">
      <div className="empty-icon"><AlertCircle size={23} /></div>
      <p className="eyebrow">BACKEND CONNECTION</p>
      <h2>Your learning space is not connected yet.</h2>
      <p>Start the FastAPI server, then refresh this page. The frontend expects the API at <code>http://127.0.0.1:8000</code>.</p>
      <button className="button button-primary" onClick={onRetry}>Try again <RotateCcw size={15} /></button>
    </div>
  );
}

export default ApiUnavailable;
