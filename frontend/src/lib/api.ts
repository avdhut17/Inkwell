/**
 * Shared HTTP and Server-Sent Events helpers for InkWell.
 */
// Use absolute URL for SSR, relative for browser (via Vite proxy).
// Must match vite.config.ts proxy target and backend `port` (config.py).
const isBrowser = typeof window !== 'undefined';
const BACKEND_PORT = 5000;
export const API_BASE = isBrowser ? '/api' : `http://127.0.0.1:${BACKEND_PORT}/api`;

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }

  // 204 No Content (e.g. DELETE) has no body to parse.
  if (res.status === 204) return undefined as T;

  return res.json();
}

/**
 * Read a Server-Sent Events stream.
 *
 * Returns when the server sends `event: done` or `data: [DONE]`, and reports
 * `event: error` through `onError`. Without the error branch a failed stream
 * would never resolve and the caller would wait forever.
 */
export async function apiStream(
  path: string,
  requestOptions: RequestInit,
  onChunk: (chunk: string) => void,
  onDone: () => void,
  onError: (err: Error) => void
) {
  const res = await fetch(`${API_BASE}${path}`, requestOptions);

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    onError(new Error(err.detail || `HTTP ${res.status}`));
    return;
  }

  const reader = res.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let lastData = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const lines = buffer.split('\n');
    buffer = lines.pop() || '';

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        lastData = line.slice(6);
        if (lastData === '[DONE]') {
          onDone();
          return;
        }
        onChunk(lastData);
      } else if (line.startsWith('event: done')) {
        onDone();
        return;
      } else if (line.startsWith('event: error')) {
        // sse-starlette emits the message on a `data:` line before `event:`
        onError(new Error(lastData || 'Stream failed'));
        return;
      }
    }
  }
}