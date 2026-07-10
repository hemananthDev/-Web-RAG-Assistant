import { useState, useEffect, useRef } from 'react';
import { api } from '../services/api';
import ConfirmDialog from '../components/ConfirmDialog';
import StatusBadge from '../components/StatusBadge';

export default function ChatInterface({ session, onNavigate }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState(null);
  const [showClearDialog, setShowClearDialog] = useState(false);
  const [sessionDetail, setSessionDetail] = useState(null);
  const messagesEndRef = useRef(null);
  const streamRef = useRef(null);

  useEffect(() => {
    loadHistory();
    loadSessionDetail();
    return () => {
      if (streamRef.current) streamRef.current.cancel();
    };
  }, [session.session_id]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, status]);

  const loadHistory = async () => {
    try {
      const history = await api.getChatHistory(session.session_id);
      setMessages(history);
    } catch (err) {
      console.error('Failed to load history:', err);
    }
  };

  const loadSessionDetail = async () => {
    try {
      const detail = await api.getSession(session.session_id);
      setSessionDetail(detail);
    } catch (err) {
      console.error('Failed to load session detail:', err);
    }
  };

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const question = input.trim();
    setInput('');
    setLoading(true);
    setStatus(null);

    // Add user message immediately
    const userMsg = { role: 'user', content: question, timestamp: new Date().toISOString() };
    setMessages(prev => [...prev, userMsg]);

    // Start streaming
    let fullAnswer = '';
    let sources = [];

    const stream = api.askQuestionStream(session.session_id, question, {
      onStatus: (s) => setStatus(s),
      onToken: (token) => {
        fullAnswer += token;
        setMessages(prev => {
          const updated = [...prev];
          const lastIdx = updated.length - 1;
          if (updated[lastIdx]?.role === 'assistant') {
            updated[lastIdx] = { ...updated[lastIdx], content: fullAnswer };
          } else {
            updated.push({
              role: 'assistant',
              content: fullAnswer,
              timestamp: new Date().toISOString(),
              sources: [],
            });
          }
          return updated;
        });
      },
      onSources: (s) => {
        sources = s;
        setMessages(prev => {
          const updated = [...prev];
          const lastIdx = updated.length - 1;
          if (updated[lastIdx]?.role === 'assistant') {
            updated[lastIdx] = { ...updated[lastIdx], sources: s };
          }
          return updated;
        });
      },
      onKnowledgeGap: () => setStatus('updating_knowledge'),
      onNewSources: (s) => {
        sources = [...sources, ...s];
        loadSessionDetail();
      },
      onDone: () => {
        setLoading(false);
        setStatus(null);
        loadSessionDetail();
      },
      onError: (err) => {
        setLoading(false);
        setStatus(null);
        setMessages(prev => [...prev, {
          role: 'assistant',
          content: `Error: ${err}`,
          timestamp: new Date().toISOString(),
          sources: [],
        }]);
      },
    });

    streamRef.current = stream;
  };

  const handleClearChat = async () => {
    try {
      await api.clearChat(session.session_id);
      setMessages([]);
    } catch (err) {
      console.error('Failed to clear chat:', err);
    } finally {
      setShowClearDialog(false);
    }
  };

  const statusLabels = {
    searching: '🔍 Searching the web...',
    extracting: '📄 Extracting content...',
    parsing_pdf: '📑 Parsing PDF...',
    embedding: '🧮 Creating embeddings...',
    updating_knowledge: '🔄 Updating knowledge base...',
    retrieving: '📚 Retrieving context...',
    generating: '✨ Generating answer...',
  };

  return (
    <div className="chat-container">
      <div className="chat-header">
        <div>
          <h2>{session.topic}</h2>
          <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
            {sessionDetail ? `${sessionDetail.sources.length} sources indexed` : ''}
          </span>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <button className="btn btn-secondary" onClick={() => setShowClearDialog(true)}>
            Clear Chat
          </button>
          <button className="btn btn-secondary" onClick={() => onNavigate('sessions')}>
            ← Back
          </button>
        </div>
      </div>

      <div className="chat-messages">
        {messages.length === 0 && !loading && (
          <div style={{ textAlign: 'center', color: 'var(--text-secondary)', padding: '3rem' }}>
            <p>Ask a question about <strong>{session.topic}</strong></p>
            <p style={{ fontSize: '0.85rem', marginTop: '0.5rem' }}>
              The assistant will search the web and build knowledge to answer your questions.
            </p>
          </div>
        )}

        {messages.map((msg, idx) => (
          <div key={idx} className={`message message-${msg.role}`}>
            <div style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>
            {msg.sources && msg.sources.length > 0 && (
              <div className="message-sources">
                <strong>Sources:</strong>
                {msg.sources.map((source, i) => (
                  <div key={i}>
                    <a href={source.url} target="_blank" rel="noopener noreferrer">
                      {source.title || source.url}
                    </a>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}

        {status && (
          <div className="status-indicator">
            {statusLabels[status] || status}
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <form className="chat-input-area" onSubmit={handleSend}>
        <input
          type="text"
          placeholder="Ask a question..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={loading}
          aria-label="Question input"
        />
        <button className="btn btn-primary" type="submit" disabled={loading || !input.trim()}>
          {loading ? '...' : 'Send'}
        </button>
      </form>

      {showClearDialog && (
        <ConfirmDialog
          title="Clear Chat"
          message="This will remove all chat messages but keep the knowledge base intact."
          confirmLabel="Clear"
          onConfirm={handleClearChat}
          onCancel={() => setShowClearDialog(false)}
        />
      )}
    </div>
  );
}
