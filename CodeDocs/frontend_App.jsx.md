# Documentation: `frontend/src/App.jsx`

## File Purpose Summary

This is the root application component that serves as a simple client-side router and layout container. It manages page navigation via state (rather than a dedicated routing library), renders a navigation bar, and conditionally displays the appropriate page component based on the current navigation state.

## Props

The `App` component does not accept any props — it is the top-level component rendered directly by `main.jsx`.

## Line-by-Line Explanation

```jsx
import { useState, useEffect } from 'react';
```
**Line 1:** Imports the `useState` hook from React for managing component state. `useEffect` is also imported but not used in this file (likely leftover from earlier development).

```jsx
import Home from './pages/Home';
```
**Line 2:** Imports the `Home` page component — the landing page with session creation.

```jsx
import SessionList from './pages/SessionList';
```
**Line 3:** Imports the `SessionList` page component — displays all existing knowledge sessions.

```jsx
import ChatInterface from './pages/ChatInterface';
```
**Line 4:** Imports the `ChatInterface` page component — the chat UI for a specific session.

```jsx
import ConfigView from './pages/ConfigView';
```
**Line 5:** Imports the `ConfigView` page component — displays system configuration and health.

```jsx
import './styles.css';
```
**Line 6:** Imports the global CSS stylesheet that applies styles across the entire application.

```jsx
export default function App() {
```
**Line 8:** Defines and exports the `App` functional component as the default export.

```jsx
  const [currentPage, setCurrentPage] = useState('home');
```
**Line 9:** Declares state variable `currentPage` initialized to `'home'`. This acts as a simple routing mechanism — the string value determines which page component to render.

```jsx
  const [selectedSession, setSelectedSession] = useState(null);
```
**Line 10:** Declares state variable `selectedSession` initialized to `null`. When a user navigates to the chat page, this holds the session object so `ChatInterface` knows which session to display.

```jsx
  const navigate = (page, session = null) => {
```
**Line 12:** Defines a navigation helper function that child components call to change pages. Accepts a `page` string (route identifier) and an optional `session` object.

```jsx
    setCurrentPage(page);
```
**Line 13:** Updates the current page state, triggering a re-render that shows the new page.

```jsx
    if (session) setSelectedSession(session);
```
**Line 14:** If a session object is provided (e.g., when navigating to the chat), stores it in state. Conditional to avoid clearing the session when navigating to pages that don't need it.

```jsx
  };
```
**Line 15:** Closes the `navigate` function.

```jsx
  return (
    <div className="app">
```
**Lines 17-18:** Returns the component's JSX. The outer `div` with class `app` serves as the application's root layout container.

```jsx
      <nav className="navbar">
```
**Line 19:** Navigation bar element styled by the `navbar` CSS class.

```jsx
        <div className="nav-brand" onClick={() => navigate('home')}>
```
**Line 20:** Brand/logo area — clicking it navigates to the home page. Uses an inline arrow function as the click handler.

```jsx
          <span className="nav-icon">🧠</span>
```
**Line 21:** Displays a brain emoji as the app icon.

```jsx
          <span>Web RAG Assistant</span>
```
**Line 22:** Displays the application name.

```jsx
        </div>
```
**Line 23:** Closes the nav-brand div.

```jsx
        <div className="nav-links">
```
**Line 24:** Container for the navigation link buttons.

```jsx
          <button
            className={currentPage === 'home' ? 'active' : ''}
            onClick={() => navigate('home')}
          >
            Home
          </button>
```
**Lines 25-30:** Home navigation button. Conditionally applies the `active` CSS class when the current page is `'home'`, providing visual feedback for the active route.

```jsx
          <button
            className={currentPage === 'sessions' ? 'active' : ''}
            onClick={() => navigate('sessions')}
          >
            Sessions
          </button>
```
**Lines 31-36:** Sessions navigation button with the same pattern — applies `active` class when on the sessions page.

```jsx
          <button
            className={currentPage === 'config' ? 'active' : ''}
            onClick={() => navigate('config')}
          >
            Config
          </button>
```
**Lines 37-42:** Config navigation button with the same active-state pattern.

```jsx
        </div>
      </nav>
```
**Lines 43-44:** Closes the nav-links div and the nav element.

```jsx
      <main className="main-content">
```
**Line 46:** Main content area where page components are rendered.

```jsx
        {currentPage === 'home' && <Home onNavigate={navigate} />}
```
**Line 47:** Conditional rendering — shows `Home` component when `currentPage` is `'home'`. Passes `navigate` as the `onNavigate` prop so `Home` can trigger navigation.

```jsx
        {currentPage === 'sessions' && (
          <SessionList onNavigate={navigate} />
        )}
```
**Lines 48-50:** Shows `SessionList` component when `currentPage` is `'sessions'`.

```jsx
        {currentPage === 'chat' && selectedSession && (
          <ChatInterface
            session={selectedSession}
            onNavigate={navigate}
          />
        )}
```
**Lines 51-56:** Shows `ChatInterface` when `currentPage` is `'chat'` AND a session is selected. Passes both the `session` object and the `navigate` function as props.

```jsx
        {currentPage === 'config' && <ConfigView />}
```
**Line 57:** Shows `ConfigView` component when `currentPage` is `'config'`. This component doesn't need navigation props since it's purely informational.

```jsx
      </main>
    </div>
  );
}
```
**Lines 58-61:** Closes the main element, root div, return statement, and function.

## React Patterns and Hooks Used

| Pattern/Hook | Description |
|--------------|-------------|
| `useState` | Manages `currentPage` and `selectedSession` for client-side routing |
| Conditional Rendering | Uses `&&` short-circuit evaluation to show/hide page components based on state |
| Lifting State Up | Navigation state lives in `App` and is passed down as callbacks (`onNavigate`) to child components |
| Prop Drilling | The `navigate` function is passed to every page component as `onNavigate` |
| State-based Routing | Instead of React Router, uses simple state to determine which component renders — suitable for small SPAs |
| CSS Class Toggling | Conditionally applies `active` class to nav buttons via ternary expressions |

## Notes

- `useEffect` is imported but unused — this is dead code that could be cleaned up.
- There is no URL-based routing — the browser URL does not change when navigating. This means browser back/forward buttons won't work and deep links are not supported.
- The `navigate` function only sets `selectedSession` if a session is provided, meaning it persists from a previous navigation even when switching to non-chat pages.
