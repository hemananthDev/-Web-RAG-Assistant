# Documentation: `frontend/src/pages/Home.jsx`

## File Purpose Summary

The `Home` component is the landing page of the Web RAG Assistant application. It provides a form for creating new knowledge sessions by entering a topic. Upon successful creation, it navigates the user to the chat interface for the new session. It also offers a link to view existing sessions.

## Props

| Prop | Type | Required | Description |
|------|------|----------|-------------|
| `onNavigate` | `function(page: string, session?: object)` | Yes | Callback function to navigate to other pages. Called with `'chat'` and the new session object after creation, or `'sessions'` to view existing sessions. |

## Line-by-Line Explanation

```jsx
import { useState } from 'react';
```
**Line 1:** Imports the `useState` hook from React for managing form state, loading state, and error state.

```jsx
import { api } from '../services/api';
```
**Line 2:** Imports the `api` service module to make the `createSession` API call.

```jsx
export default function Home({ onNavigate }) {
```
**Line 4:** Defines and exports the `Home` functional component. Destructures `onNavigate` from props.

```jsx
  const [topic, setTopic] = useState('');
```
**Line 5:** State for the topic input field value, initialized to an empty string.

```jsx
  const [loading, setLoading] = useState(false);
```
**Line 6:** Loading state to track whether a session creation request is in progress. Used to disable the form during submission.

```jsx
  const [error, setError] = useState('');
```
**Line 7:** Error state to display error messages if session creation fails.

```jsx
  const handleCreate = async (e) => {
```
**Line 9:** Defines the form submission handler as an async function (since it makes an API call). Receives the form submit event.

```jsx
    e.preventDefault();
```
**Line 10:** Prevents the default form submission behavior (which would cause a page reload).

```jsx
    if (!topic.trim()) return;
```
**Line 11:** Guard clause — if the topic is empty or whitespace-only, exits early without submitting.

```jsx
    setLoading(true);
    setError('');
```
**Lines 13-14:** Sets loading to true (disables UI) and clears any previous error message.

```jsx
    try {
      const session = await api.createSession(topic.trim());
```
**Lines 15-16:** Calls the API to create a new session with the trimmed topic string. Awaits the response which contains the new session object.

```jsx
      onNavigate('chat', session);
```
**Line 17:** On success, navigates to the chat interface, passing the newly created session object.

```jsx
    } catch (err) {
      setError(err.message);
```
**Lines 18-19:** If the API call fails, captures the error message and stores it in state for display.

```jsx
    } finally {
      setLoading(false);
    }
```
**Lines 20-22:** Regardless of success or failure, resets the loading state to re-enable the form.

```jsx
  };
```
**Line 23:** Closes the `handleCreate` function.

```jsx
  return (
    <div className="home">
```
**Lines 25-26:** Returns the component JSX wrapped in a container div with class `home`.

```jsx
      <h1>🧠 Web RAG Assistant</h1>
```
**Line 27:** Main heading with the application name and brain emoji.

```jsx
      <p>
        Create a knowledge session on any topic. The assistant will automatically
        search the web, crawl relevant pages, extract content, and build a
        knowledge base you can query with natural language.
      </p>
```
**Lines 28-32:** Descriptive paragraph explaining what the application does. Provides user guidance.

```jsx
      <form className="create-session-form" onSubmit={handleCreate}>
```
**Line 34:** Form element with a CSS class and the `handleCreate` submit handler.

```jsx
        <input
          type="text"
          placeholder="Enter a topic (e.g., Quantum Computing)"
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          disabled={loading}
          aria-label="Topic name"
        />
```
**Lines 35-42:** Controlled text input for the topic:
- `value={topic}` — binds to state (controlled component pattern)
- `onChange` — updates state on every keystroke
- `disabled={loading}` — prevents input during submission
- `aria-label` — accessibility label for screen readers (since there's no visible `<label>` element)

```jsx
        <button className="btn btn-primary" type="submit" disabled={loading || !topic.trim()}>
          {loading ? 'Creating...' : 'Create Session'}
        </button>
```
**Lines 43-45:** Submit button:
- Disabled when loading OR when the topic is empty/whitespace
- Shows "Creating..." text during loading, otherwise "Create Session"
- `type="submit"` triggers the form's `onSubmit` handler

```jsx
      </form>
```
**Line 46:** Closes the form element.

```jsx
      {error && <p style={{ color: 'var(--error)' }}>{error}</p>}
```
**Line 48:** Conditional rendering — if `error` is truthy, displays it in a paragraph with error color (using a CSS custom property).

```jsx
      <div style={{ marginTop: '2rem' }}>
        <button className="btn btn-secondary" onClick={() => onNavigate('sessions')}>
          View Existing Sessions
        </button>
      </div>
```
**Lines 50-54:** A secondary action button that navigates to the sessions list page. Wrapped in a div with top margin for spacing.

```jsx
    </div>
  );
}
```
**Lines 55-57:** Closes the container div, return statement, and function.

## React Patterns and Hooks Used

| Pattern/Hook | Description |
|--------------|-------------|
| `useState` | Manages three pieces of state: `topic`, `loading`, and `error` |
| Controlled Component | The input's value is bound to state, making React the single source of truth |
| Form Submission | Uses `<form onSubmit>` pattern with `e.preventDefault()` for SPA behavior |
| Async Event Handler | The submit handler is async to await the API call |
| Conditional Rendering | Error message only renders when `error` is truthy (short-circuit `&&`) |
| Loading State Pattern | Disables interactive elements and shows loading text during async operations |
| Callback Props | Uses `onNavigate` passed from parent to trigger navigation |
| `try/catch/finally` | Standard async error handling with guaranteed cleanup in `finally` |

## Notes

- The form provides good UX with disabled states, loading indicators, and error messages.
- The `aria-label` on the input improves accessibility for screen readers.
- The component follows the "optimistic navigation" pattern — navigating immediately after a successful API response rather than polling for completion.
