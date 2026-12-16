# Сценарий для CI: заглушка уже запущена (python -m tg_fixture), гоняем бота и проверяем журнал.
# Падает с ошибкой, если бот ответил не то.
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from examples import demo_bot  # noqa: E402

BASE = os.getenv("TG_API_BASE", "http://127.0.0.1:8081")


def fixture(path, method="POST", **body):
    data = json.dumps(body).encode() if method == "POST" else None
    request = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.load(response)["result"]


def main():
    demo_bot.API_BASE = BASE
    fixture("/fixture/reset")
    fixture("/fixture/message", text="/start")
    offset = demo_bot.poll(timeout=0)
    fixture("/fixture/click", data="yes")
    demo_bot.poll(offset, timeout=0)

    replies = [c["params"]["text"] for c in fixture("/fixture/calls?method=sendMessage", method="GET")]
    answered = fixture("/fixture/calls?method=answerCallbackQuery", method="GET")
    print("бот ответил:", replies)
    if replies != ["Подтвердить?", "Принято, подтвердил"] or len(answered) != 1:
        sys.exit("сценарий не прошёл")
    print("ок")


if __name__ == "__main__":
    main()
