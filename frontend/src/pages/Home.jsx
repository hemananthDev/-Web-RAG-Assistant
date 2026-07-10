import { useState } from 'react';
import { api } from '../services/api';

export default function Home({ onNavigate }) {
  const [topic, setTopic] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!topic.trim()) return;

    setLoading(true);
    setError('');
    try {
      const session = await api.createSession(topic.trim());
      onNavigate('chat', session);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="home">
      <h1>🧠 Web RAG Assistant</h1>
      <p>
        Create a knowledge session on any topic. The assistant will automatically
        search the web, crawl relevant pages, extract content, and build a
        knowledge base you can query with natural language.
      </p>

      <form className="create-session-form" onSubmit={handleCreate}>
        <input
          type="text"
          placeholder="Enter a topic (e.g., Quantum Computing)"
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          disabled={loading}
          aria-label="Topic name"
        />
        <button className="btn btn-primary" type="submit" disabled={loading || !topic.trim()}>
          {loading ? 'Creating...' : 'Create Session'}
        </button>
      </form>

      {error && <p style={{ color: 'var(--error)' }}>{error}</p>}

      <div style={{ marginTop: '2rem' }}>
        <button className="btn btn-secondary" onClick={() => onNavigate('sessions')}>
          View Existing Sessions
        </button>
      </div>
    </div>
  );
}
