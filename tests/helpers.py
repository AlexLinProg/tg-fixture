import json
import threading
import unittest
import urllib.error
import urllib.request

from tg_fixture.server import make_server


class FixtureTestCase(unittest.TestCase):
    """Поднимает заглушку на свободном порту для каждого теста."""

    def setUp(self):
        self.server = make_server(port=0)
        self.server.RequestHandlerClass.log_message = lambda *args: None
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def post(self, path, **body):
        request = urllib.request.Request(
            self.base + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            return error.code, json.load(error)

    def calls(self, method=None):
        url = self.base + "/fixture/calls" + (f"?method={method}" if method else "")
        with urllib.request.urlopen(url, timeout=5) as response:
            return json.load(response)["result"]
