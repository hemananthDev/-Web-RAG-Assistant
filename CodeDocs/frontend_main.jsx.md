# Documentation: `frontend/src/main.jsx`

## File Purpose Summary

This is the entry point of the React application. It mounts the root `App` component into the DOM using React 18's `createRoot` API. It wraps the application in `React.StrictMode` to enable additional development checks and warnings.

## Props

This file does not define any components that accept props.

## Line-by-Line Explanation

```jsx
import React from 'react'
```
**Line 1:** Imports the React library. Required for JSX transformation and for accessing `React.StrictMode`.

```jsx
import ReactDOM from 'react-dom/client'
```
**Line 2:** Imports the `react-dom/client` module which provides the `createRoot` method introduced in React 18 for concurrent rendering.

```jsx
import App from './App'
```
**Line 3:** Imports the root `App` component from the local `./App.jsx` file. This is the top-level component that manages all pages and navigation.

```jsx
ReactDOM.createRoot(document.getElementById('root')).render(
```
**Line 5:** Calls `ReactDOM.createRoot()` to create a React root attached to the DOM element with id `root` (defined in `index.html`). Then calls `.render()` to render the React tree into that root. This is the React 18 concurrent mode API, replacing the legacy `ReactDOM.render()`.

```jsx
  <React.StrictMode>
```
**Line 6:** Wraps the app in `React.StrictMode`, a development-only wrapper that:
- Identifies components with unsafe lifecycles
- Warns about deprecated API usage
- Detects unexpected side effects by double-invoking certain lifecycle methods
- Does not render any visible UI or affect production builds

```jsx
    <App />
```
**Line 7:** Renders the root `App` component, which contains all application routing and layout logic.

```jsx
  </React.StrictMode>,
```
**Line 8:** Closing tag for `React.StrictMode`.

```jsx
)
```
**Line 9:** Closing parenthesis for the `.render()` call.

## React Patterns and Hooks Used

| Pattern | Description |
|---------|-------------|
| `createRoot` API | React 18 concurrent rendering entry point, replacing `ReactDOM.render()` |
| `React.StrictMode` | Development helper that activates additional checks and warnings for descendant components |
| Single Entry Point | Standard Vite/React pattern where a single file bootstraps the entire app into a DOM node |

## Notes

- The `root` DOM element is expected to exist in the `index.html` file served by Vite.
- No CSS is imported here; global styles are imported at the `App` level.
- This file has no state, effects, or business logic — it is purely bootstrapping.
