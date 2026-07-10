# Documentation: `frontend/src/pages/ChatInterface.jsx`

## File Purpose Summary

The `ChatInterface` component is the main conversational UI for interacting with a knowledge session. It displays chat history, handles user input, streams AI responses in real-time using SSE, shows pipeline status updates (searching, generating, etc.), renders source citations, and provides actions to clear chat history or navigate back. This is the most complex component in the frontend.

## Props

| Prop | Type | Required | Description |
|------|------|----------|-------------|
| `session` | `object` | Yes | The session object containing at minimum `session_id` and `topic`. Used to identify which session to interact with. |
| `onNavigate` | `function(page: string, session?: object)` | Yes | Callback to navigate to other pages. Used for the "Back" button to return to the sessions list. |

### Expected `session` Object Shape

```javascript
{
  session_id: string,
  topic: string,
  // ... other fields from the API
}
```

## Line-by-Line Explanation

```jsx
import { useState, useEffect, useRef } from 'react';
```
**Line 1:** Imports three hooks: `useState` for state management, `useEffect` for side effects (data fetching, cleanup), and `useRef` for mutable refs (scroll target, stream handle).

```jsx
import { api } from '../services/api';
```
**Line 2:** Imports the API service for fetching history, session details, clearing chat, and streaming.

```jsx
import ConfirmDialog from '../components/ConfirmDialog';
```
**Line 3:** Imports the confirmation dialog used when clearing chat history.

```jsx
import StatusBadge from '../components/StatusBadge';
```
**Line 4:** Imports the `StatusBadge` component. **Note:** This is imported but never used in the JSX — it appears to be dead code.

```jsx
export default function ChatInterface({ session, onNavigate }) {
```
**Line 6:** Defines and exports the `ChatInterface` component, destructuring `session` and `onNavigate` from props.

```jsx
  const [messages, setMessages] = useState([]);
```
**Line 7:** State array holding all chat messages (both user and assistant). Each message has `role`, `content`, `timestamp`, and optionally `sources`.

```jsx
  const [input, setInput] = useState('');
```
**Line 8:** State for the text input field (controlled component).

```jsx
  const [loading, setLoading] = useState(false);
```
**Line 9:** Boolean state indicating whether a response is currently being streamed.

```jsx
  const [status, setStatus] = useState(null);
```
**Line 10:** Current pipeline status string (e.g., `'searching'`, `'generating'`). Shown as a status indicator below messages.

```jsx
  const [showClearDialog, setShowClearDialog] = useState(false);
```
**Line 11:** Controls visibility of the "Clear Chat" confirmation dialog.

```jsx
  const [sessionDetail, setSessionDetail] = useState(null);
```
**Line 12:** Holds detailed session info (including source list) fetched separately from the session summary.

```jsx
  const messagesEndRef = useRef(null);
```
**Line 13:** Ref attached to an invisible div at the bottom of the messages list, used to scroll to the latest message.

```jsx
  const streamRef = useRef(null);
```
**Line 14:** Ref holding the current stream handle (returned by `api.askQuestionStream`). Used for cleanup/cancellation.

---

### Effects

```jsx
  useEffect(() => {
    loadHistory();
    loadSessionDetail();
    return () => {
      if (streamRef.current) streamRef.current.cancel();
    };
  }, [session.session_id]);
```
**Lines 16-22:** Effect that runs when the component mounts or when `session.session_id` changes:
- Loads chat history from the API
- Loads session details (source count, etc.)
- **Cleanup function:** Cancels any in-progress stream when the component unmounts or the session changes (prevents memory leaks and orphaned network requests)

```jsx
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, status]);
```
**Lines 24-26:** Auto-scroll effect — whenever `messages` or `status` changes, smoothly scrolls to the bottom of the chat. Uses optional chaining since the ref may not be attached yet.

---

### Data Loading Functions

```jsx
  const loadHistory = async () => {
    try {
      const history = await api.getChatHistory(session.session_id);
      setMessages(history);
    } catch (err) {
      console.error('Failed to load history:', err);
    }
  };
```
**Lines 28-34:** Fetches existing chat history for the session and populates the messages state.

```jsx
  const loadSessionDetail = async () => {
    try {
      const detail = await api.getSession(session.session_id);
      setSessionDetail(detail);
    } catch (err) {
      console.error('Failed to load session detail:', err);
    }
  };
```
**Lines 36-42:** Fetches detailed session info (including source list) to display metadata like "X sources indexed".

---

### Message Sending & Streaming

```jsx
  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;
```
**Lines 44-46:** Form submit handler. Prevents default form behavior. Guards against empty input or submitting while already loading.

```jsx
    const question = input.trim();
    setInput('');
    setLoading(true);
    setStatus(null);
```
**Lines 48-51:** Captures the trimmed question, clears the input field immediately (better UX), sets loading state, and clears any previous status.

```jsx
    // Add user message immediately
    const userMsg = { role: 'user', content: question, timestamp: new Date().toISOString() };
    setMessages(prev => [...prev, userMsg]);
```
**Lines 53-54:** Immediately adds the user's message to the display (optimistic UI) before waiting for the API response.

```jsx
    // Start streaming
    let fullAnswer = '';
    let sources = [];
```
**Lines 56-58:** Local variables to accumulate the streamed answer tokens and sources.

```jsx
    const stream = api.askQuestionStream(session.session_id, question, {
```
**Line 60:** Initiates the streaming API call, passing the session ID, question, and a callbacks object.

```jsx
      onStatus: (s) => setStatus(s),
```
**Line 61:** Status callback — updates the status indicator (e.g., "Searching the web...").

```jsx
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
```
**Lines 62-78:** Token callback — accumulates tokens into `fullAnswer` and updates the messages state:
- If the last message is already an assistant message, updates its content with the full accumulated answer
- If not (first token), creates a new assistant message
- This produces a "typing" effect as tokens arrive incrementally

```jsx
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
```
**Lines 79-88:** Sources callback — when sources arrive, attaches them to the last assistant message for citation display.

```jsx
      onKnowledgeGap: () => setStatus('updating_knowledge'),
```
**Line 89:** Knowledge gap callback — updates the status to show that the system detected insufficient knowledge and is enriching it.

```jsx
      onNewSources: (s) => {
        sources = [...sources, ...s];
        loadSessionDetail();
      },
```
**Lines 90-93:** New sources callback — when additional sources are added during knowledge gap enrichment, merges them and refreshes session details. **Note:** This callback is defined but may not be triggered by the current API client (the `api.js` doesn't dispatch `onNewSources`).

```jsx
      onDone: () => {
        setLoading(false);
        setStatus(null);
        loadSessionDetail();
      },
```
**Lines 94-98:** Completion callback — clears loading and status state, refreshes session details to reflect any new sources added.

```jsx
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
```
**Lines 99-107:** Error callback — clears loading state and appends an error message as an assistant message so the user sees what went wrong.

```jsx
    });

    streamRef.current = stream;
  };
```
**Lines 108-110:** Stores the stream handle in the ref for cleanup purposes (so the effect cleanup can cancel it).

---

### Clear Chat Handler

```jsx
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
```
**Lines 112-120:** Calls the API to clear chat history, then empties the local messages array. Closes the dialog regardless of outcome.

---

### Status Labels

```jsx
  const statusLabels = {
    searching: '🔍 Searching the web...',
    extracting: '📄 Extracting content...',
    parsing_pdf: '📑 Parsing PDF...',
    embedding: '🧮 Creating embeddings...',
    updating_knowledge: '🔄 Updating knowledge base...',
    retrieving: '📚 Retrieving context...',
    generating: '✨ Generating answer...',
  };
```
**Lines 122-130:** Maps status codes from the backend to user-friendly labels with emoji indicators.

---

### JSX Rendering

```jsx
  return (
    <div className="chat-container">
```
**Lines 132-133:** Root container for the chat interface.

```jsx
      <div className="chat-header">
        <div>
          <h2>{session.topic}</h2>
          <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
            {sessionDetail ? `${sessionDetail.sources.length} sources indexed` : ''}
          </span>
        </div>
```
**Lines 134-140:** Header section showing the session topic and the number of indexed sources (only when session detail is loaded).

```jsx
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <button className="btn btn-secondary" onClick={() => setShowClearDialog(true)}>
            Clear Chat
          </button>
          <button className="btn btn-secondary" onClick={() => onNavigate('sessions')}>
            ← Back
          </button>
        </div>
      </div>
```
**Lines 141-148:** Header action buttons — "Clear Chat" (opens confirmation dialog) and "Back" (navigates to sessions list).

```jsx
      <div className="chat-messages">
```
**Line 150:** Scrollable container for chat messages.

```jsx
        {messages.length === 0 && !loading && (
          <div style={{ textAlign: 'center', color: 'var(--text-secondary)', padding: '3rem' }}>
            <p>Ask a question about <strong>{session.topic}</strong></p>
            <p style={{ fontSize: '0.85rem', marginTop: '0.5rem' }}>
              The assistant will search the web and build knowledge to answer your questions.
            </p>
          </div>
        )}
```
**Lines 151-158:** Empty state — shown only when there are no messages and nothing is loading. Provides a helpful prompt to the user.

```jsx
        {messages.map((msg, idx) => (
          <div key={idx} className={`message message-${msg.role}`}>
            <div style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>
```
**Lines 160-162:** Maps over messages to render them. Each message:
- Uses array index as key (acceptable here since messages are append-only)
- Gets a role-based CSS class (`message-user` or `message-assistant`) for styling
- Content uses `white-space: pre-wrap` to preserve newlines and formatting from the AI response

```jsx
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
```
**Lines 163-174:** Source citations — if the message has sources, renders them as clickable links:
- Opens in a new tab (`target="_blank"`)
- `rel="noopener noreferrer"` prevents the opened page from accessing `window.opener` (security best practice)
- Falls back to URL if no title is available

```jsx
          </div>
        ))}
```
**Lines 175-176:** Closes the message div and the map callback.

```jsx
        {status && (
          <div className="status-indicator">
            {statusLabels[status] || status}
          </div>
        )}
```
**Lines 178-182:** Status indicator — shows the current pipeline status with a friendly label. Falls back to the raw status string if not in the labels map.

```jsx
        <div ref={messagesEndRef} />
      </div>
```
**Lines 184-185:** Invisible div at the bottom of the messages — the auto-scroll effect targets this element with `scrollIntoView`.

```jsx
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
```
**Lines 187-198:** Input form at the bottom:
- Controlled text input with accessibility label
- Disabled during loading to prevent concurrent submissions
- Submit button shows "..." while loading, "Send" otherwise
- Button disabled when loading or input is empty

```jsx
      {showClearDialog && (
        <ConfirmDialog
          title="Clear Chat"
          message="This will remove all chat messages but keep the knowledge base intact."
          confirmLabel="Clear"
          onConfirm={handleClearChat}
          onCancel={() => setShowClearDialog(false)}
        />
      )}
```
**Lines 200-208:** Conditionally renders the clear chat confirmation dialog.

```jsx
    </div>
  );
}
```
**Lines 209-211:** Closes the container, return statement, and function.

## React Patterns and Hooks Used

| Pattern/Hook | Description |
|--------------|-------------|
| `useState` (×6) | Manages messages, input, loading, status, dialog visibility, and session detail |
| `useEffect` with dependency | Fetches data on mount and cleans up streams on unmount/session change |
| `useEffect` for scroll | Auto-scrolls to bottom when messages or status change |
| `useRef` (×2) | `messagesEndRef` for scroll targeting; `streamRef` for stream cancellation |
| Cleanup Function | Returns a cleanup function from `useEffect` to abort in-progress streams |
| Controlled Component | Input field bound to state |
| Optimistic UI | Adds user message immediately before waiting for a response |
| Streaming State Updates | Incrementally updates the last assistant message as tokens arrive |
| Callback-based Event Handling | Passes a callbacks object to the streaming API for different event types |
| Conditional Rendering | Empty state, status indicator, source citations, and confirm dialog |
| Event Propagation | Form submission with `e.preventDefault()` |

## Notes

- `StatusBadge` is imported but never used — dead import that should be removed.
- `onNewSources` callback is defined but the `api.js` streaming implementation does not dispatch it — it may be intended for future use or is a leftover.
- Using array index as `key` for messages is generally discouraged, but is acceptable here since messages are only appended (never reordered or removed mid-list during normal operation).
- The component effectively manages a complex state machine (idle → loading → streaming → done/error) using multiple `useState` hooks rather than a reducer.
