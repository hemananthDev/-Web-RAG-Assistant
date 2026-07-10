import { useState, useEffect } from 'react';
import { api } from '../services/api';
import ConfirmDialog from '../components/ConfirmDialog';

export default function SessionList({ onNavigate }) {
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [deleteTarget, setDeleteTarget] = useState(null);

  useEffect(() => {
    loadSessions();
  }, []);

  const loadSessions = async () => {
    setLoading(true);
    try {
      const data = await api.listSessions();
      setSessions(data);
    } catch (err) {
      console.error('Failed to load sessions:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await api.deleteSession(deleteTarget.session_id);
      setSessions(sessions.filter(s => s.session_id !== deleteTarget.session_id));
    } catch (err) {
      console.error('Failed to delete session:', err);
    } finally {
      setDeleteTarget(null);
    }
  };

  const formatDate = (dateStr) => {
    return new Date(dateStr).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (loading) {
    return (
      <div className="loading">
        <div className="spinner" />
        <span>Loading sessions...</span>
      </div>
    );
  }

  return (
    <div className="session-list">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h2>Knowledge Sessions</h2>
        <button className="btn btn-primary" onClick={() => onNavigate('home')}>
          + New Session
        </button>
      </div>

      {sessions.length === 0 ? (
        <div className="card" style={{ textAlign: 'center', padding: '3rem' }}>
          <p style={{ color: 'var(--text-secondary)' }}>
            No sessions yet. Create one to get started!
          </p>
        </div>
      ) : (
        sessions.map((session) => (
          <div
            key={session.session_id}
            className="card session-card"
            onClick={() => onNavigate('chat', session)}
          >
            <div className="session-info">
              <h3>{session.topic}</h3>
              <div className="session-meta">
                <span>📅 {formatDate(session.created_at)}</span>
                <span>📄 {session.source_count} sources</span>
                <span>💬 {session.message_count} messages</span>
              </div>
            </div>
            <div className="session-actions" onClick={(e) => e.stopPropagation()}>
              <span className={`badge badge-${session.status === 'active' ? 'success' : 'warning'}`}>
                {session.status}
              </span>
              <button
                className="btn btn-danger"
                style={{ padding: '0.5rem 0.75rem', fontSize: '0.8rem' }}
                onClick={() => setDeleteTarget(session)}
              >
                Delete
              </button>
            </div>
          </div>
        ))
      )}

      {deleteTarget && (
        <ConfirmDialog
          title="Delete Session"
          message={`Are you sure you want to delete "${deleteTarget.topic}"? This will remove all data including the knowledge base.`}
          confirmLabel="Delete"
          onConfirm={handleDelete}
          onCancel={() => setDeleteTarget(null)}
        />
      )}
    </div>
  );
}
