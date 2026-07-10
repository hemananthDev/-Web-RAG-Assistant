# Documentation: `frontend/src/services/api.js`

## File Purpose Summary

This module is the API client layer for the frontend. It provides a centralized interface (`api` object) for all HTTP communication with the FastAPI backend at `http://localhost:8000/api`. It includes a generic `request()` helper for standard REST calls and a specialized `askQuestionStream()` method that handles Server-Sent Events (SSE) streaming for real-time chat responses.

## Props

This is not a React component — it is a plain JavaScript service module. It exports a single `api` object.

## Exported API

| Method | Description |
|--------|-------------|
| `api.getHealth()` | GET `/api/health` — Health check |
| `api.getStatus()` | GET `/api/status` — System status |
| `api.getConfig()` | GET `/api/config` — Current configuration |
| `api.createSession(topic)` | POST `/api/sessions` — Create a new session |
| `api.listSessions()` | GET `/api/sessions` — List all sessions |
| `api.getSession(id)` | GET `/api/sessions/{id}` — Get session details |
| `api.deleteSession(id)` | DELETE `/api/sessions/{id}` — Delete a session |
| `api.clearChat(id)` | POST `/api/sessions/{id}/clear` — Clear chat history |
| `api.getChatHistory(id)` | GET `/api/sessions/{id}/history` — Get chat messages |
| `api.askQuestion(sessionId, question)` | POST `/api/sessions/{id}/ask` — Ask (non-streaming) |
| `api.askQuestionStream(sessionId, question, callbacks)` | POST `/api/sessions/{id}/ask/stream` — Ask with streaming |

## Line-by-Line Explanation

```javascript
const API_BASE = 'http://localhost:8000/api';
```
**Line 1:** Defines the base URL constant for all API requests. Hardcoded to localhost:8000, the default backend address.

```javascript
async function request(path, options = {}) {
```
**Line 3:** Defines a generic async helper function that wraps `fetch()`. Accepts a relative `path` (appended to `API_BASE`) and an optional `options` object for method, body, headers, etc.

```javascript
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
```
**Lines 4-7:** Makes the HTTP request using the Fetch API. Constructs the full URL by concatenating `API_BASE` and `path`. Sets `Content-Type: application/json` as a default header, allowing it to be overridden via `options.headers`. Spreads remaining options (method, body, signal, etc.).

```javascript
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(error.detail || 'Request failed');
  }
```
**Lines 8-11:** Error handling — if the HTTP response status is not 2xx, attempts to parse the error body as JSON (FastAPI typically returns `{detail: "..."}` on errors). Falls back to `response.statusText` if JSON parsing fails. Throws an `Error` with the detail message for callers to catch.

```javascript
  if (response.status === 204) return null;
```
**Line 12:** Handles 204 No Content responses (e.g., from DELETE operations) by returning `null` instead of trying to parse an empty body.

```javascript
  return response.json();
}
```
**Lines 13-14:** For successful responses with content, parses and returns the JSON body as a JavaScript object.

---

### REST Methods

```javascript
export const api = {
```
**Line 16:** Exports a named `api` object containing all API methods.

```javascript
  // Health & Status
  getHealth: () => request('/health'),
  getStatus: () => request('/status'),
  getConfig: () => request('/config'),
```
**Lines 17-20:** Three simple GET requests with no parameters for health check, system status, and configuration endpoints.

```javascript
  // Sessions
  createSession: (topic) => request('/sessions', {
    method: 'POST',
    body: JSON.stringify({ topic }),
  }),
```
**Lines 22-25:** Creates a new session by POSTing a JSON body with the `topic` field.

```javascript
  listSessions: () => request('/sessions'),
```
**Line 26:** GET request to list all sessions.

```javascript
  getSession: (id) => request(`/sessions/${id}`),
```
**Line 27:** GET request for a specific session's details using template literal for the ID.

```javascript
  deleteSession: (id) => request(`/sessions/${id}`, { method: 'DELETE' }),
```
**Line 28:** DELETE request to remove a session.

```javascript
  clearChat: (id) => request(`/sessions/${id}/clear`, { method: 'POST' }),
```
**Line 29:** POST request to clear chat history for a session (keeps the knowledge base).

```javascript
  getChatHistory: (id) => request(`/sessions/${id}/history`),
```
**Line 30:** GET request to retrieve all chat messages for a session.

```javascript
  // Questions
  askQuestion: (sessionId, question) => request(`/sessions/${sessionId}/ask`, {
    method: 'POST',
    body: JSON.stringify({ question }),
  }),
```
**Lines 32-35:** Non-streaming question endpoint — sends a question and waits for the full response.

---

### Streaming Method

```javascript
  // Streaming
  askQuestionStream: (sessionId, question, callbacks) => {
```
**Lines 37-38:** Defines the streaming version of the question endpoint. Takes:
- `sessionId` — the target session
- `question` — the user's question text
- `callbacks` — an object with callback functions for different stream events

```javascript
    const controller = new AbortController();
```
**Line 39:** Creates an `AbortController` to allow cancellation of the fetch request. The returned object exposes a `cancel()` method that triggers `controller.abort()`.

```javascript
    const eventSource = new EventSource(
      `${API_BASE}/sessions/${sessionId}/ask/stream`
    );
```
**Lines 40-42:** Creates an `EventSource` object. **Note:** This is dead code — it is immediately abandoned in favor of the `fetch()`-based approach below, since `EventSource` only supports GET requests and cannot send a POST body.

```javascript
    // SSE doesn't support POST body natively, use fetch with SSE parsing
    fetch(`${API_BASE}/sessions/${sessionId}/ask/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
      signal: controller.signal,
    }).then(async (response) => {
```
**Lines 44-50:** The actual streaming implementation using `fetch()` with a POST body. The `signal` property connects the request to the `AbortController` for cancellation support. The `.then()` handles the response asynchronously.

```javascript
      const reader = response.body.getReader();
```
**Line 51:** Gets a `ReadableStream` reader from the response body to read chunks incrementally.

```javascript
      const decoder = new TextDecoder();
```
**Line 52:** Creates a `TextDecoder` to convert raw byte chunks (`Uint8Array`) to UTF-8 strings.

```javascript
      let buffer = '';
```
**Line 53:** Initializes a buffer string to accumulate partial lines across chunks (SSE events may be split across network packets).

```javascript
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
```
**Lines 55-57:** Infinite loop that reads chunks from the stream. Destructures `done` (boolean indicating stream end) and `value` (the chunk data). Breaks the loop when the stream is complete.

```javascript
        buffer += decoder.decode(value, { stream: true });
```
**Line 59:** Decodes the chunk and appends to the buffer. The `{ stream: true }` option tells the decoder to expect more data, preventing premature completion of multi-byte characters.

```javascript
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';
```
**Lines 60-61:** Splits the buffer on newlines. The last element (potentially an incomplete line) is popped back into the buffer. Complete lines are processed below.

```javascript
        for (const line of lines) {
          if (line.startsWith('event:')) {
            const event = line.slice(6).trim();
            continue;
          }
```
**Lines 63-67:** Iterates through complete lines. If a line starts with `event:`, extracts the event type (but doesn't use it — the data payload is self-describing). Continues to the next line.

```javascript
          if (line.startsWith('data:')) {
            const dataStr = line.slice(5).trim();
            if (!dataStr) continue;
```
**Lines 68-70:** If a line starts with `data:`, extracts the data content after the prefix. Skips empty data lines.

```javascript
            try {
              const data = JSON.parse(dataStr);
```
**Lines 71-72:** Attempts to parse the data string as JSON.

```javascript
              // Parse based on the most recent event
              if (data.token !== undefined) callbacks.onToken?.(data.token);
              else if (data.status) callbacks.onStatus?.(data.status);
              else if (data.sources) callbacks.onSources?.(data.sources);
              else if (data.detected) callbacks.onKnowledgeGap?.();
              else if (data.complete) callbacks.onDone?.();
              else if (data.error) callbacks.onError?.(data.error);
```
**Lines 73-79:** Dispatches the parsed data to the appropriate callback based on the payload structure:
- `data.token` — A text token for progressive answer rendering
- `data.status` — A status update (e.g., "searching", "generating")
- `data.sources` — Source citations for the answer
- `data.detected` — Knowledge gap was detected
- `data.complete` — Stream is complete
- `data.error` — An error occurred

Uses optional chaining (`?.`) so missing callbacks don't throw.

```javascript
            } catch (e) {
              // skip malformed data
            }
```
**Lines 80-82:** Silently catches JSON parse errors for malformed data lines.

```javascript
          }
        }
      }
      callbacks.onDone?.();
```
**Lines 83-86:** After the stream ends (reader is done), calls `onDone` to signal completion.

```javascript
    }).catch((err) => {
      if (err.name !== 'AbortError') {
        callbacks.onError?.(err.message);
      }
    });
```
**Lines 87-91:** Catches errors from the fetch promise. Ignores `AbortError` (triggered by user cancellation) but forwards other errors to the `onError` callback.

```javascript
    return { cancel: () => controller.abort() };
  },
};
```
**Lines 93-95:** Returns an object with a `cancel` method that aborts the fetch request. This allows the caller (e.g., `ChatInterface`) to cancel an in-progress stream when the component unmounts or the user navigates away.

## Patterns Used

| Pattern | Description |
|---------|-------------|
| Service Module | Encapsulates all API logic in one importable module, decoupling data fetching from components |
| Generic Request Wrapper | Single `request()` function handles common concerns (headers, error parsing, 204 handling) |
| Streaming with Fetch API | Uses `ReadableStream` reader for SSE-style streaming over POST (since `EventSource` only supports GET) |
| AbortController | Provides cancellation support for long-running streaming requests |
| Callback-based Streaming | Uses a callbacks object pattern for event dispatch rather than promises (appropriate for streaming) |
| Optional Chaining (`?.`) | Safely calls callbacks that may not be provided |
| Error Boundary | Distinguishes between user-initiated aborts and actual errors |

## Notes

- The `EventSource` instantiation on line 40-42 is dead code — it's never used or closed. This is a potential resource leak if the browser actually opens the connection.
- `API_BASE` is hardcoded; in production, this would typically come from an environment variable (e.g., `import.meta.env.VITE_API_URL`).
- The `request` function always sets `Content-Type: application/json` even for GET requests where it's unnecessary (but harmless).
