# Documentation: `frontend/src/pages/SessionList.jsx`

## File Purpose Summary

The `SessionList` component displays all existing knowledge sessions in a card-based list. It supports loading sessions from the API, navigating to a session's chat interface, and deleting sessions with a confirmation dialog. It shows session metadata (creation date, source count, message count, status) and handles empty/loading states.

## Props

| Prop | Type | Required | Description |
|------|------|----------|-------------|
| `onNavigate` | `function(page: string, session?: object)` | Yes | Callback function to navigate to other pages. Called with `'home'` to create a new session or `'chat'` with a session object to open a chat. |

## Line-by-Line Explanation

```jsx
import { useState, useEffect } from 'react';
```
**Line 1:** Imports `useState` for managing state and `useEffect` for triggering the initial data fetch on mount.

```jsx
import { api } from '../services/api';
```
**Line 2:** Imports the API service for fetching and deleting sessions.

```jsx
import ConfirmDialog from '../components/ConfirmDialog';
```
**Line 3:** Imports the `ConfirmDialog` component used to confirm session deletion.

```jsx
export default function SessionList({ onNavigate }) {
```
**Line 5:** Defines and exports the `SessionList` component. Destructures `onNavigate` from props.

```jsx
  const [sessions, setSessions] = useState([]);
```
**Line 6:** State for the list of sessions, initialized to an empty array.

```jsx
  const [loading, setLoading] = useState(true);
```
**Line 7:** Loading state initialized to `true` since data is fetched immediately on mount.

```jsx
  const [deleteTarget, setDeleteTarget] = useState(null);
```
**Line 8:** Holds the session object targeted for deletion. When non-null, the confirmation dialog is shown.

```jsx
  useEffect(() => {
    loadSessions();
  }, []);
```
**Lines 10-12:** Runs `loadSessions()` once on component mount (empty dependency array `[]`). This fetches the session list from the API.

```jsx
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
```
**Lines 14-23:** Async function that fetches all sessions from the API:
- Sets loading to true
- Calls `api.listSessions()` and stores the result in state
- Logs errors to console (no user-visible error state)
- Always clears loading state in `finally`

```jsx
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
```
**Lines 25-35:** Handles session deletion:
- Guard clause if no delete target is set
- Calls the API to delete the session
- Optimistically removes the session from the local state array using `filter()`
- Logs errors to console
- Clears the `deleteTarget` (closes the dialog) regardless of outcome

```jsx
  const formatDate = (dateStr) => {
    return new Date(dateStr).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };
```
**Lines 37-44:** Utility function that formats an ISO date string into a human-readable format (e.g., "Jul 10, 2026, 07:01 AM") using the `Intl.DateTimeFormat` API via `toLocaleDateString`.

```jsx
  if (loading) {
    return (
      <div className="loading">
        <div className="spinner" />
        <span>Loading sessions...</span>
      </div>
    );
  }
```
**Lines 46-52:** Early return pattern — if still loading, renders a spinner with loading text instead of the main content.

```jsx
  return (
    <div className="session-list">
```
**Lines 54-55:** Main container for the session list.

```jsx
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h2>Knowledge Sessions</h2>
        <button className="btn btn-primary" onClick={() => onNavigate('home')}>
          + New Session
        </button>
      </div>
```
**Lines 56-61:** Header row with flexbox layout — title on the left, "New Session" button on the right that navigates to the home page.

```jsx
      {sessions.length === 0 ? (
        <div className="card" style={{ textAlign: 'center', padding: '3rem' }}>
          <p style={{ color: 'var(--text-secondary)' }}>
            No sessions yet. Create one to get started!
          </p>
        </div>
      ) : (
```
**Lines 63-69:** Conditional rendering — if no sessions exist, shows an empty state card with helpful text.

```jsx
        sessions.map((session) => (
          <div
            key={session.session_id}
            className="card session-card"
            onClick={() => onNavigate('chat', session)}
          >
```
**Lines 70-75:** Maps over sessions to render clickable cards. Each card:
- Uses `session_id` as the React key for efficient reconciliation
- Has card styling classes
- Clicking the card navigates to the chat interface for that session

```jsx
            <div className="session-info">
              <h3>{session.topic}</h3>
              <div className="session-meta">
                <span>📅 {formatDate(session.created_at)}</span>
                <span>📄 {session.source_count} sources</span>
                <span>💬 {session.message_count} messages</span>
              </div>
            </div>
```
**Lines 76-83:** Left side of the card showing session information:
- Topic as a heading
- Metadata row with formatted date, source count, and message count (with emoji indicators)

```jsx
            <div className="session-actions" onClick={(e) => e.stopPropagation()}>
```
**Line 84:** Right side actions container. `e.stopPropagation()` prevents clicks on action buttons from bubbling up to the card's `onClick` handler (which would navigate to chat).

```jsx
              <span className={`badge badge-${session.status === 'active' ? 'success' : 'warning'}`}>
                {session.status}
              </span>
```
**Lines 85-87:** Status badge — shows green (`badge-success`) if active, yellow (`badge-warning`) otherwise.

```jsx
              <button
                className="btn btn-danger"
                style={{ padding: '0.5rem 0.75rem', fontSize: '0.8rem' }}
                onClick={() => setDeleteTarget(session)}
              >
                Delete
              </button>
```
**Lines 88-94:** Delete button styled as a small danger button. Clicking it sets the `deleteTarget` state, which triggers the confirmation dialog.

```jsx
            </div>
          </div>
        ))
      )}
```
**Lines 95-98:** Closes the session-actions div, the card div, the map callback, and the ternary expression.

```jsx
      {deleteTarget && (
        <ConfirmDialog
          title="Delete Session"
          message={`Are you sure you want to delete "${deleteTarget.topic}"? This will remove all data including the knowledge base.`}
          confirmLabel="Delete"
          onConfirm={handleDelete}
          onCancel={() => setDeleteTarget(null)}
        />
      )}
```
**Lines 100-108:** Conditionally renders the `ConfirmDialog` when a delete target is set:
- Shows the session topic in the confirmation message
- `onConfirm` triggers the actual deletion
- `onCancel` clears the delete target (closes the dialog)

```jsx
    </div>
  );
}
```
**Lines 109-111:** Closes the container div, return statement, and function.

## React Patterns and Hooks Used

| Pattern/Hook | Description |
|--------------|-------------|
| `useState` | Manages `sessions` array, `loading` boolean, and `deleteTarget` object |
| `useEffect` with `[]` | Fetches data once on component mount (equivalent to `componentDidMount`) |
| Early Return for Loading | Returns a different UI tree when loading, avoiding nested conditionals |
| Conditional Rendering | Ternary for empty state vs. session list; `&&` for confirmation dialog |
| List Rendering with `map` | Iterates over sessions array to render cards with unique `key` props |
| Event Propagation Control | Uses `e.stopPropagation()` to prevent click events on action buttons from triggering the parent's click handler |
| Optimistic UI Update | Removes the deleted session from local state immediately after successful API call |
| Confirmation Pattern | Uses a "target" state variable to track which item is being acted on, rendering a dialog when non-null |
| Callback Props | Delegates navigation to parent via `onNavigate` |

## Notes

- Error handling for the list fetch only logs to console — the user sees no error indication if the API is unreachable (they just see the loading spinner forever, then an empty list).
- The `formatDate` function is defined inside the component and recreated on every render. It could be extracted as a utility function if needed elsewhere.
- The delete operation updates local state optimistically but after the API call succeeds (not truly optimistic — it waits for success before removing from the list).
