import { useState, useEffect } from 'react';
import { api } from '../services/api';

export default function ConfigView() {
  const [config, setConfig] = useState(null);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [configData, healthData] = await Promise.all([
        api.getConfig(),
        api.getHealth(),
      ]);
      setConfig(configData);
      setHealth(healthData);
    } catch (err) {
      console.error('Failed to load config:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="loading">
        <div className="spinner" />
        <span>Loading configuration...</span>
      </div>
    );
  }

  if (!config) {
    return (
      <div className="card" style={{ textAlign: 'center' }}>
        <p style={{ color: 'var(--error)' }}>Failed to load configuration. Is the backend running?</p>
      </div>
    );
  }

  const configItems = [
    { label: 'Ollama URL', value: config.ollama_base_url },
    { label: 'LLM Model', value: config.llm_model },
    { label: 'Embedding Model', value: config.embedding_model },
    { label: 'Max Search Results', value: config.max_search_results },
    { label: 'Max Crawl Depth', value: config.max_crawl_depth },
    { label: 'Max Recursive Pages', value: config.max_recursive_pages },
    { label: 'Chunk Size', value: config.chunk_size },
    { label: 'Chunk Overlap', value: config.chunk_overlap },
    { label: 'Retrieval Top K', value: config.retrieval_top_k },
    { label: 'Similarity Threshold', value: config.similarity_threshold },
    { label: 'Knowledge Gap Threshold', value: config.knowledge_gap_threshold },
    { label: 'Temperature', value: config.temperature },
    { label: 'Max Tokens', value: config.max_tokens },
    { label: 'Streaming', value: config.streaming ? 'Enabled' : 'Disabled' },
    { label: 'PDF Support', value: config.pdf_support ? 'Enabled' : 'Disabled' },
    { label: 'Duplicate Detection', value: config.duplicate_detection ? 'Enabled' : 'Disabled' },
  ];

  return (
    <div>
      <h2 style={{ marginBottom: '1.5rem' }}>Configuration</h2>

      {health && (
        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <h3 style={{ marginBottom: '1rem' }}>System Health</h3>
          <div style={{ display: 'flex', gap: '1.5rem' }}>
            <span className={`badge badge-${health.ollama_connected ? 'success' : 'error'}`}>
              Ollama: {health.ollama_connected ? 'Connected' : 'Disconnected'}
            </span>
            <span className={`badge badge-${health.vectordb_available ? 'success' : 'error'}`}>
              VectorDB: {health.vectordb_available ? 'Available' : 'Unavailable'}
            </span>
            <span className="badge badge-success">
              Version: {health.version}
            </span>
          </div>
        </div>
      )}

      <div className="card">
        <h3 style={{ marginBottom: '1rem' }}>Settings</h3>
        <div className="config-grid">
          {configItems.map((item) => (
            <div key={item.label} className="config-item">
              <label>{item.label}</label>
              <span>{String(item.value)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
