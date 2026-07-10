const API_BASE = 'http://localhost:8000/api';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(error.detail || 'Request failed');
  }
  if (response.status === 204) return null;
  return response.json();
}

export const api = {
  // Health & Status
  getHealth: () => request('/health'),
  getStatus: () => request('/status'),
  getConfig: () => request('/config'),

  // Sessions
  createSession: (topic) => request('/sessions', {
    method: 'POST',
    body: JSON.stringify({ topic }),
  }),
  listSessions: () => request('/sessions'),
  getSession: (id) => request(`/sessions/${id}`),
  deleteSession: (id) => request(`/sessions/${id}`, { method: 'DELETE' }),
  clearChat: (id) => request(`/sessions/${id}/clear`, { method: 'POST' }),
  getChatHistory: (id) => request(`/sessions/${id}/history`),

  // Questions
  askQuestion: (sessionId, question) => request(`/sessions/${sessionId}/ask`, {
    method: 'POST',
    body: JSON.stringify({ question }),
  }),

  // Streaming
  askQuestionStream: (sessionId, question, callbacks) => {
    const controller = new AbortController();
    const eventSource = new EventSource(
      `${API_BASE}/sessions/${sessionId}/ask/stream`
    );

    // SSE doesn't support POST body natively, use fetch with SSE parsing
    fetch(`${API_BASE}/sessions/${sessionId}/ask/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
      signal: controller.signal,
    }).then(async (response) => {
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('event:')) {
            const event = line.slice(6).trim();
            continue;
          }
          if (line.startsWith('data:')) {
            const dataStr = line.slice(5).trim();
            if (!dataStr) continue;
            try {
              const data = JSON.parse(dataStr);
              // Parse based on the most recent event
              if (data.token !== undefined) callbacks.onToken?.(data.token);
              else if (data.status) callbacks.onStatus?.(data.status);
              else if (data.sources) callbacks.onSources?.(data.sources);
              else if (data.detected) callbacks.onKnowledgeGap?.();
              else if (data.complete) callbacks.onDone?.();
              else if (data.error) callbacks.onError?.(data.error);
            } catch (e) {
              // skip malformed data
            }
          }
        }
      }
      callbacks.onDone?.();
    }).catch((err) => {
      if (err.name !== 'AbortError') {
        callbacks.onError?.(err.message);
      }
    });

    return { cancel: () => controller.abort() };
  },
};
