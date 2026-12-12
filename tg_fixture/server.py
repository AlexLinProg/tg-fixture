import json
import re
import threading
import time
from urllib.parse import parse_qsl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BOT_PATH = re.compile(r"^/bot([^/]+)/(\w+)$")
BOT_USER = {"id": 1, "is_bot": True, "first_name": "Fixture", "username": "fixture_bot"}


class Fixture:
    def __init__(self):
        self.lock = threading.Lock()
        self.next_message_id = 1

    def call(self, method, params):
        handler = getattr(self, "m_" + method, None)
        if handler is None:
            return 404, {"ok": False, "error_code": 404, "description": "Not Found: method not found"}
        return 200, {"ok": True, "result": handler(params)}

    def m_getMe(self, params):
        return BOT_USER

    def m_sendMessage(self, params):
        message = {
            "message_id": self.next_message_id,
            "from": BOT_USER,
            "chat": {"id": int(params["chat_id"]), "type": "private"},
            "date": int(time.time()),
            "text": params["text"],
        }
        self.next_message_id += 1
        return message


class Handler(BaseHTTPRequestHandler):
    fixture = None

    def send_json(self, status, body):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def read_params(self):
        params = dict(parse_qsl(self.path.partition("?")[2]))
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return params
        raw = self.rfile.read(length)
        if self.headers.get("Content-Type", "").startswith("application/json"):
            params.update(json.loads(raw))
        else:
            params.update(parse_qsl(raw.decode()))
        return params

    def handle_any(self):
        match = BOT_PATH.match(self.path.split("?")[0])
        if not match:
            self.send_json(404, {"ok": False, "error_code": 404, "description": "Not Found"})
            return
        status, body = self.fixture.call(match.group(2), self.read_params())
        self.send_json(status, body)

    do_GET = handle_any
    do_POST = handle_any


def make_server(host="127.0.0.1", port=8081, fixture=None):
    handler = type("BoundHandler", (Handler,), {"fixture": fixture or Fixture()})
    return ThreadingHTTPServer((host, port), handler)


if __name__ == "__main__":
    server = make_server()
    print("слушаю на http://127.0.0.1:8081")
    server.serve_forever()
