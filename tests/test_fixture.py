import time

from tests.helpers import FixtureTestCase

BUTTONS = {"inline_keyboard": [[{"text": "Да", "callback_data": "yes"}]]}


class FixtureTest(FixtureTestCase):
    def test_any_token_works(self):
        status, body = self.post("/botwhatever/getMe")
        self.assertEqual(status, 200)
        self.assertTrue(body["result"]["is_bot"])

    def test_user_message_reaches_get_updates(self):
        self.post("/fixture/message", text="привет")
        _, body = self.post("/botTEST/getUpdates")
        self.assertEqual([u["message"]["text"] for u in body["result"]], ["привет"])

    def test_offset_confirms_old_updates(self):
        self.post("/fixture/message", text="раз")
        self.post("/fixture/message", text="два")
        _, body = self.post("/botTEST/getUpdates", offset=2)
        self.assertEqual([u["update_id"] for u in body["result"]], [2])
        _, body = self.post("/botTEST/getUpdates")
        self.assertEqual(len(body["result"]), 1)

    def test_click_needs_bot_message(self):
        status, _ = self.post("/fixture/click", data="yes")
        self.assertEqual(status, 404)

    def test_click_uses_last_bot_message(self):
        _, sent = self.post("/botTEST/sendMessage", chat_id=42, text="Подтвердить?", reply_markup=BUTTONS)
        self.post("/fixture/click", data="yes")
        _, body = self.post("/botTEST/getUpdates")
        query = body["result"][0]["callback_query"]
        self.assertEqual(query["data"], "yes")
        self.assertEqual(query["message"]["message_id"], sent["result"]["message_id"])
        self.assertEqual(query["message"]["reply_markup"], BUTTONS)

    def test_bad_requests(self):
        self.assertEqual(self.post("/botTEST/sendMessage", chat_id=42)[0], 400)
        self.assertEqual(self.post("/botTEST/answerCallbackQuery")[0], 400)
        self.assertEqual(self.post("/botTEST/getUpdates", offset="abc")[0], 400)
        self.assertEqual(self.post("/botTEST/deleteEverything")[0], 404)

    def test_journal_and_reset(self):
        self.post("/botTEST/getMe")
        self.post("/botTEST/sendMessage", chat_id=42, text="hi")
        self.assertEqual([c["method"] for c in self.calls()], ["getMe", "sendMessage"])
        self.assertEqual(self.calls("sendMessage")[0]["params"]["text"], "hi")
        self.post("/fixture/reset")
        self.assertEqual(self.calls(), [])

    def test_long_polling_returns_empty_after_timeout(self):
        started = time.monotonic()
        _, body = self.post("/botTEST/getUpdates", timeout=0.3)
        self.assertEqual(body["result"], [])
        self.assertGreaterEqual(time.monotonic() - started, 0.25)
