# Сценарий целиком: пользователь пишет /start, жмёт кнопку, бот отвечает.
# Настоящий токен не нужен, бот ходит в заглушку.
from examples import demo_bot
from tests.helpers import FixtureTestCase


class DemoBotTest(FixtureTestCase):
    def setUp(self):
        super().setUp()
        demo_bot.API_BASE = self.base
        demo_bot.TOKEN = "test-token"

    def test_start_shows_buttons(self):
        self.post("/fixture/message", text="/start")
        demo_bot.poll(timeout=0)
        sent = self.calls("sendMessage")[-1]["params"]
        self.assertEqual(sent["text"], "Подтвердить?")
        self.assertEqual(sent["reply_markup"], demo_bot.KEYBOARD)

    def test_click_yes(self):
        self.post("/fixture/message", text="/start")
        offset = demo_bot.poll(timeout=0)
        self.post("/fixture/click", data="yes")
        demo_bot.poll(offset, timeout=0)
        self.assertEqual(len(self.calls("answerCallbackQuery")), 1)
        self.assertEqual(self.calls("sendMessage")[-1]["params"]["text"], "Принято, подтвердил")

    def test_click_no(self):
        self.post("/fixture/message", text="/start")
        offset = demo_bot.poll(timeout=0)
        self.post("/fixture/click", data="no")
        demo_bot.poll(offset, timeout=0)
        self.assertEqual(self.calls("sendMessage")[-1]["params"]["text"], "Окей, отменил")
