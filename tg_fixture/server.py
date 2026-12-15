import json
import re
import threading
import time
from urllib.parse import parse_qsl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BOT_PATH = re.compile(r"^/bot([^/]+)/(\w+)$")
BOT_USER = {"id": 1, "is_bot": True, "first_name": "Fixture", "username": "fixture_bot"}
TEST_USER = {"id": 42, "is_bot": False, "first_name": "Tester"}


class BadRequest(Exception):
    pass


def require(params, *names):
    for name in names:
        if params.get(name) in (None, ""):
            raise BadRequest(f"Bad Request: {name} is empty")


class Fixture:
    def __init__(self):
        self.lock = threading.Lock()
        self.new_update = threading.Condition(self.lock)
        self.reset()

    def reset(self):
        self.next_message_id = 1
        self.next_update_id = 1
        self.updates = []
        self.sent = []
        self.next_callback_id = 1
        self.calls = []

    def push_update(self, update):
        with self.lock:
            update["update_id"] = self.next_update_id
            self.next_update_id += 1
            self.updates.append(update)
            self.new_update.notify_all()
            return update

    def user_message(self, chat_id, text):
        with self.lock:
            message_id = self.next_message_id
            self.next_message_id += 1
        message = {
            "message_id": message_id,
            "from": dict(TEST_USER, id=int(chat_id)),
            "chat": {"id": int(chat_id), "type": "private"},
            "date": int(time.time()),
            "text": text,
        }
        return self.push_update({"message": message})

    def click(self, data, message_id=None):
        # жмём кнопку под последним сообщением бота (или под конкретным)
        with self.lock:
            candidates = [m for m in self.sent if message_id is None or m["message_id"] == int(message_id)]
            if not candidates:
                raise LookupError("бот ещё не отправлял такого сообщения")
            message = candidates[-1]
            callback_id = str(self.next_callback_id)
            self.next_callback_id += 1
        callback = {
            "id": callback_id,
            "from": dict(TEST_USER, id=message["chat"]["id"]),
            "message": message,
            "chat_instance": "fixture",
            "data": data,
        }
        return self.push_update({"callback_query": callback})

    def call(self, method, params):
        handler = getattr(self, "m_" + method, None)
        if handler is None:
            return 404, {"ok": False, "error_code": 404, "description": "Not Found: method not found"}
        with self.lock:
            self.calls.append({"method": method, "params": params})
            try:
                result = handler(params)
            except BadRequest as error:
                return 400, {"ok": False, "error_code": 400, "description": str(error)}
        return 200, {"ok": True, "result": result}

    def m_getMe(self, params):
        return BOT_USER

    def m_getUpdates(self, params):
        try:
            offset = int(params.get("offset", 0))
            limit = int(params.get("limit", 100))
            timeout = min(float(params.get("timeout", 0)), 30)
        except (TypeError, ValueError):
            raise BadRequest("Bad Request: offset and limit must be numbers")
        # как в настоящем api: offset подтверждает всё, что было до него
        if offset:
            self.updates = [u for u in self.updates if u["update_id"] >= offset]
        # long polling: если апдейтов нет, ждём до timeout секунд
        if not self.updates and timeout > 0:
            self.new_update.wait(timeout)
        return self.updates[:limit]

    def m_sendMessage(self, params):
        require(params, "chat_id", "text")
        try:
            chat_id = int(params["chat_id"])
        except ValueError:
            raise BadRequest("Bad Request: chat not found")
        message = {
            "message_id": self.next_message_id,
            "from": BOT_USER,
            "chat": {"id": chat_id, "type": "private"},
            "date": int(time.time()),
            "text": params["text"],
        }
        markup = params.get("reply_markup")
        if markup:
            message["reply_markup"] = json.loads(markup) if isinstance(markup, str) else markup
        self.next_message_id += 1
        self.sent.append(message)
        return message

    def m_answerCallbackQuery(self, params):
        require(params, "callback_query_id")
        return True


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
        try:
            self.route()
        except (ValueError, KeyError) as error:
            self.send_json(400, {"ok": False, "error_code": 400, "description": f"Bad Request: {error}"})

    def route(self):
        path = self.path.split("?")[0]
        if path == "/fixture/calls":
            with self.fixture.lock:
                calls = list(self.fixture.calls)
            method = dict(parse_qsl(self.path.partition("?")[2])).get("method")
            if method:
                calls = [c for c in calls if c["method"] == method]
            self.send_json(200, {"ok": True, "result": calls})
            return
        if path == "/fixture/reset" and self.command == "POST":
            with self.fixture.lock:
                self.fixture.reset()
            self.send_json(200, {"ok": True, "result": True})
            return
        if path == "/fixture/updates" and self.command == "POST":
            self.send_json(200, {"ok": True, "result": self.fixture.push_update(self.read_params())})
            return
        if path == "/fixture/message" and self.command == "POST":
            params = self.read_params()
            update = self.fixture.user_message(params.get("chat_id", TEST_USER["id"]), params["text"])
            self.send_json(200, {"ok": True, "result": update})
            return
        if path == "/fixture/click" and self.command == "POST":
            params = self.read_params()
            try:
                update = self.fixture.click(params["data"], params.get("message_id"))
            except LookupError as error:
                self.send_json(404, {"ok": False, "description": str(error)})
                return
            self.send_json(200, {"ok": True, "result": update})
            return
        match = BOT_PATH.match(path)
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

