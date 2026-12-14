# Маленький бот для примера: на /start спрашивает "Подтвердить?" с двумя кнопками
# и отвечает на нажатие. Ходит в api через TG_API_BASE, так что его можно натравить на заглушку.
import json
import os
import urllib.request

API_BASE = os.getenv("TG_API_BASE", "https://api.telegram.org")
TOKEN = os.getenv("BOT_TOKEN", "your_token_here")

KEYBOARD = {"inline_keyboard": [[
    {"text": "Да", "callback_data": "yes"},
    {"text": "Нет", "callback_data": "no"},
]]}
ANSWERS = {"yes": "Принято, подтвердил", "no": "Окей, отменил"}


def api(method, **params):
    request = urllib.request.Request(
        f"{API_BASE}/bot{TOKEN}/{method}",
        data=json.dumps(params).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=35) as response:
        return json.load(response)["result"]


def handle(update):
    if "message" in update:
        message = update["message"]
        if message.get("text") == "/start":
            api("sendMessage", chat_id=message["chat"]["id"], text="Подтвердить?", reply_markup=KEYBOARD)
    elif "callback_query" in update:
        query = update["callback_query"]
        api("answerCallbackQuery", callback_query_id=query["id"])
        text = ANSWERS.get(query["data"], "Не понял кнопку")
        api("sendMessage", chat_id=query["message"]["chat"]["id"], text=text)


def poll(offset=0, timeout=30):
    updates = api("getUpdates", offset=offset, timeout=timeout)
    for update in updates:
        handle(update)
        offset = update["update_id"] + 1
    return offset


if __name__ == "__main__":
    offset = 0
    while True:
        offset = poll(offset)
