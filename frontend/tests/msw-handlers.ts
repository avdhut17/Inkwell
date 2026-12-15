import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

const API_BASE = '/api';

export const server = setupServer(
  http.get(`${API_BASE}/health`, () => HttpResponse.json({ status: 'ok', ollama: 'connected', model: 'phi3:3.8b' })),
  http.get(`${API_BASE}/messages`, () => HttpResponse.json([])),
  http.get(`${API_BASE}/themes`, () => HttpResponse.json([])),
  http.post(`${API_BASE}/messages`, async ({ request }) => {
    const body = await request.json();
    if (!body.content?.trim()) {
      return HttpResponse.json({ detail: 'Content cannot be empty' }, { status: 400 });
    }
    return HttpResponse.json({ id: Date.now(), ...body, created_at: new Date().toISOString(), reply_to_id: null }, { status: 201 });
  }),
  http.post(`${API_BASE}/messages/:id/stream`, () => {
    const stream = new ReadableStream({
      async start(controller) {
        controller.enqueue('data: chunk 1\n\n');
        controller.enqueue('data: chunk 2\n\n');
        controller.enqueue('event: done\ndata: [DONE]\n\n');
        controller.close();
      }
    });
    return new HttpResponse(stream, { headers: { 'Content-Type': 'text/event-stream' } });
  })
);