"""Minimal Ollama stub for Playwright E2E tests.

The real server depends on a multi-GB local model whose CPU inference can
take minutes (or hang under load), which makes browser tests slow and
flaky. This stub speaks just enough of the Ollama HTTP API for the backend:
list models, stream a canned chat reply as NDJSON, and accept pulls.

Run standalone:  python tests/e2e/stub-ollama.py [port]
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL = "gemma3:4b"
REPLY = "I hear you. That sounds like a lot to carry. " "What's been on your mind lately?"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep test output clean
        pass

    def _json(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _ndjson(self, lines):
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        for line in lines:
            self.wfile.write((json.dumps(line) + "\n").encode())
            self.wfile.flush()

    def do_GET(self):
        if self.path.startswith("/api/tags"):
            self._json(
                {
                    "models": [
                        {
                            "name": MODEL,
                            "model": MODEL,
                            "size": 0,
                            "digest": "stub",
                            "details": {},
                        }
                    ]
                }
            )
        else:
            self._json({})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)  # discard request body

        if self.path.startswith("/api/chat"):
            words = REPLY.split(" ")
            chunks = [
                {
                    "model": MODEL,
                    "message": {
                        "role": "assistant",
                        "content": word + (" " if i < len(words) - 1 else ""),
                    },
                    "done": False,
                }
                for i, word in enumerate(words)
            ]
            chunks[-1]["done"] = True
            self._ndjson(chunks)
        elif self.path.startswith("/api/pull"):
            self._ndjson([{"status": "pulling"}, {"status": "success"}])
        else:
            self._json({})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 11435
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
