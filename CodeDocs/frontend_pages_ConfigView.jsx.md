# Documentation: `frontend/src/pages/ConfigView.jsx`

## File Purpose Summary

The `ConfigView` component displays the application's current configuration settings and system health status. It fetches both the configuration and health check data from the API in parallel and renders them in a read-only grid layout. It handles loading and error states gracefully.

## Props

This component does not accept any props. It is self-contained and fetches its own data.

## Line-by-Line Explanation

```jsx
import { useState, useEffect } from 'react';
```
**Line 1:** Imports `useState` for managing state and `useEffect` for triggering data fetch on mount.

```jsx
import { api } from '../services/api';
```
**Line 2:** Imports the API service for fetching configuration and health data.

```jsx
export default function ConfigView() {
```
**Line 4:** Defines and exports the `ConfigView` component. Takes no props.

```jsx
  const [config, setConfig] = useState(null);
```
**Line 5:** State for the configuration object, initialized to `null` (used to detect loading failure).

```jsx
  const [health, setHealth] = useState(null);
```
**Line 6:** State for the health check response, initialized to `null`.

```jsx
  const [loading, setLoading] = useState(true);
```
**Line 7:** Loading state initialized to `true` since data is fetched immediately.

```jsx
  useEffect(() => {
    loadData();
  }, []);
```
**Lines 9-11:** Effect runs once on mount to fetch data.

```jsx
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
```
**Lines 13-25:** Async function that fetches both config and health data in parallel using `Promise.all()`:
- Destructures the results into `configData` and `healthData`
- Stores both in state
- On error, logs to console (config remains `null`, triggering the error UI)
- Always clears loading state

---

### Loading State

```jsx
  if (loading) {
    return (
      <div className="loading">
        <div className="spinner" />
        <span>Loading configuration...</span>
      </div>
    );
  }
```
**Lines 27-33:** Early return — shows spinner while data is being fetched.

---

### Error State

```jsx
  if (!config) {
    return (
      <div className="card" style={{ textAlign: 'center' }}>
        <p style={{ color: 'var(--error)' }}>Failed to load configuration. Is the backend running?</p>
      </div>
    );
  }
```
**Lines 35-40:** If config is still `null` after loading completes, the API call failed. Shows a helpful error message suggesting the backend may not be running.

---

### Config Items Definition

```jsx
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
```
**Lines 42-59:** Defines an array of configuration display items, each with a `label` and `value`. Boolean values are converted to human-readable "Enabled"/"Disabled" strings. This data-driven approach makes the UI easy to extend by adding items to the array.

---

### JSX Rendering

```jsx
  return (
    <div>
      <h2 style={{ marginBottom: '1.5rem' }}>Configuration</h2>
```
**Lines 61-63:** Main container with a styled heading.

```jsx
      {health && (
        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <h3 style={{ marginBottom: '1rem' }}>System Health</h3>
          <div style={{ display: 'flex', gap: '1.5rem' }}>
```
**Lines 65-68:** Health section — only renders if health data was successfully loaded. Uses a card layout with flexbox for the badges.

```jsx
            <span className={`badge badge-${health.ollama_connected ? 'success' : 'error'}`}>
              Ollama: {health.ollama_connected ? 'Connected' : 'Disconnected'}
            </span>
```
**Lines 69-71:** Ollama connection status badge — green if connected, red if not. Uses template literal for dynamic class name.

```jsx
            <span className={`badge badge-${health.vectordb_available ? 'success' : 'error'}`}>
              VectorDB: {health.vectordb_available ? 'Available' : 'Unavailable'}
            </span>
```
**Lines 72-74:** VectorDB availability badge — same pattern as above.

```jsx
            <span className="badge badge-success">
              Version: {health.version}
            </span>
```
**Lines 75-77:** Version badge — always green (informational, not a status check).

```jsx
          </div>
        </div>
      )}
```
**Lines 78-80:** Closes the flex container, card div, and conditional block.

```jsx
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
```
**Lines 82-92:** Settings card:
- Uses CSS grid (`config-grid` class) for layout
- Maps over `configItems` array to render label/value pairs
- Uses `item.label` as the React key (unique within this list)
- Wraps value in `String()` to handle numeric values safely

```jsx
    </div>
  );
}
```
**Lines 93-95:** Closes the container, return statement, and function.

## React Patterns and Hooks Used

| Pattern/Hook | Description |
|--------------|-------------|
| `useState` (×3) | Manages `config`, `health`, and `loading` state |
| `useEffect` with `[]` | Fetches data once on mount |
| `Promise.all()` | Parallel data fetching for config and health (reduces total load time) |
| Early Return | Separate return paths for loading and error states |
| Data-Driven Rendering | `configItems` array drives the UI — adding a config field only requires adding to the array |
| Conditional Rendering | Health section only renders when data is available |
| Dynamic CSS Classes | Template literals for conditional badge styling |

## Notes

- This is a read-only view with no user interactions beyond navigation.
- The `Promise.all()` pattern means if either request fails, both are caught by the single `catch`. If health fails but config succeeds, `config` will be set but `health` won't — the component handles this gracefully by conditionally rendering the health section.
- Actually, since `Promise.all` rejects if _any_ promise rejects, a failure in either request would leave both `config` and `health` as `null`. This could be improved by using `Promise.allSettled()` or individual try/catches for each request.
- The component doesn't provide any way to modify settings — it's purely informational.
