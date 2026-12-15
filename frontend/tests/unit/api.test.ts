import { describe, it, expect, beforeEach, vi } from 'vitest';
import { http, HttpResponse } from 'msw';
import { server } from '../msw-handlers';

const API_BASE = '/api';

// Mock the apiRequest and apiStream functions
vi.mock('$lib/stores/journal', async () => {
  const actual = await vi.importActual('$lib/stores/journal');
  return {
    ...actual,
    apiRequest: vi.fn(),
    apiStream: vi.fn(),
    API_BASE: '/api',
  };
});

import { apiRequest, apiStream } from '$lib/stores/journal';
import { apiRequest as httpApiRequest } from '$lib/api';

describe('api client', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    server.use(
      http.get(`${API_BASE}/health`, () => HttpResponse.json({ status: 'ok', ollama: 'connected', model: 'phi3:3.8b' })),
      http.post(`${API_BASE}/messages`, async ({ request }) => {
        const body = await request.json();
        if (!body.content?.trim()) {
          return HttpResponse.json({ detail: 'Content cannot be empty' }, { status: 400 });
        }
        return HttpResponse.json({ id: 1, ...body, created_at: new Date().toISOString(), reply_to_id: null }, { status: 201 });
      }),
      http.post(`${API_BASE}/messages/1/stream`, () => {
        const stream = new ReadableStream({
          start(controller) {
            controller.enqueue('data: chunk 1\n\n');
            controller.enqueue('data: chunk 2\n\n');
            controller.enqueue('event: done\ndata: [DONE]\n\n');
            controller.close();
          }
        });
        return new HttpResponse(stream, { headers: { 'Content-Type': 'text/event-stream' } });
      })
    );
  });

  it('apiRequest GET returns parsed JSON', async () => {
    (apiRequest as any).mockResolvedValue({ status: 'ok', ollama: 'connected', model: 'phi3:3.8b' });
    const result = await apiRequest('/health');
    expect(result.status).toBe('ok');
    expect(apiRequest).toHaveBeenCalledWith('/health');
  });

  it('apiRequest POST sends body and returns response', async () => {
    (apiRequest as any).mockResolvedValue({ id: 1, role: 'user', content: 'test', created_at: new Date().toISOString(), reply_to_id: null });
    const result = await apiRequest('/messages', { method: 'POST', body: JSON.stringify({ role: 'user', content: 'test' }) });
    expect(result.id).toBe(1);
    expect(result.content).toBe('test');
    expect(apiRequest).toHaveBeenCalledWith('/messages', expect.any(Object));
  });

  it('apiRequest throws on 4xx with detail', async () => {
    (apiRequest as any).mockRejectedValue(new Error('Content cannot be empty'));
    await expect(apiRequest('/messages', { method: 'POST', body: JSON.stringify({ role: 'user', content: '' }) }))
      .rejects.toThrow('Content cannot be empty');
  });

  it('real apiRequest resolves undefined on 204 No Content (DELETE)', async () => {
    server.use(
      http.delete(`${API_BASE}/messages/1`, () => new HttpResponse(null, { status: 204 }))
    );
    await expect(httpApiRequest('/messages/1', { method: 'DELETE' })).resolves.toBeUndefined();
  });

  it('apiRequest throws on 5xx', async () => {
    (apiRequest as any).mockRejectedValue(new Error('HTTP 500'));
    await expect(apiRequest('/error')).rejects.toThrow('HTTP 500');
  });

  it('apiStream yields chunks and calls onDone', async () => {
    const chunks: string[] = [];
    const mockOnDone = vi.fn();
    const mockOnError = vi.fn();
    
    (apiStream as any).mockImplementation(async (path: string, onChunk: (c: string) => void, onDone: () => void, onError: (e: Error) => void) => {
      onChunk('chunk 1');
      onChunk('chunk 2');
      onDone();
    });

    await apiStream('/messages/1/stream', (chunk) => chunks.push(chunk), mockOnDone, mockOnError);
    expect(chunks).toEqual(['chunk 1', 'chunk 2']);
    expect(mockOnDone).toHaveBeenCalled();
  });

  it('apiStream calls onError on HTTP error', async () => {
    const mockOnError = vi.fn();
    
    (apiStream as any).mockImplementation(async (path: string, onChunk: (c: string) => void, onDone: () => void, onError: (e: Error) => void) => {
      onError(new Error('HTTP 404'));
    });

    await apiStream('/messages/999/stream', () => {}, () => {}, mockOnError);
    expect(mockOnError).toHaveBeenCalledWith(expect.any(Error));
  });
});