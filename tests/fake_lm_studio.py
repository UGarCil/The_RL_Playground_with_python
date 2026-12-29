"""A small server that answers like LM Studio, so the tests need neither the program nor a model."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread


class FakeLMStudio:
    """content: what the model says. models: what is in LM Studio. questions: every question it received."""

    def __init__(self):
        self.content = '{"action": "RIGHT"}'
        self.models = [{"id": "words-to-numbers", "type": "embeddings", "state": "loaded"},
                       {"id": "too-big", "type": "llm", "state": "not-loaded"},
                       {"id": "my-model", "type": "vlm", "state": "loaded"}]
        self.status = 200
        self.questions = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def answer(self, body):
                data = json.dumps(body).encode()
                self.send_response(fake.status)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                assert self.path == "/api/v0/models"
                self.answer({"data": fake.models})

            def do_POST(self):
                assert self.path == "/v1/chat/completions"
                fake.questions.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.answer({"choices": [{"message": {"content": fake.content}}]})

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)  # port 0: any free one
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
