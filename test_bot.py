import csv

from bot_logic import MENU, TEXT, Assistant
from main import build_bot


class FakeBrain:
    def __init__(self):
        self.seen, self.fail = [], False

    def reply(self, history, message, language):
        if self.fail:
            raise RuntimeError("down")
        self.seen.append(list(history))
        return f"{language}:{message}"


def make(tmp_path):
    brain = FakeBrain()
    return brain, Assistant(brain, tmp_path / "log.csv", tmp_path / "book.csv")


def test_booking_in_both_languages(tmp_path):
    _, bot = make(tmp_path)
    for chat, lang in ((1, "en"), (2, "ru")):
        bot.set_language(chat, lang)
        assert bot.handle(chat, "u", MENU[lang][3])[0] == TEXT[lang]["name"]
        bot.handle(chat, "u", "Anna")
        assert bot.handle(chat, "u", "abc")[0] == TEXT[lang]["bad_phone"]
        bot.handle(chat, "u", "+7 900 123-45-67")
        reply, booking = bot.handle(chat, "u", "Yoga Friday")
        assert reply == TEXT[lang]["booked"] and booking["class"] == "Yoga Friday"
    rows = list(csv.reader(open(tmp_path / "book.csv", encoding="utf-8")))
    assert len(rows) == 3 and rows[1][3] == "'+7 900 123-45-67"


def test_history_menu_errors_and_csv_safety(tmp_path):
    brain, bot = make(tmp_path)
    bot.handle(1, "u", "hi")
    bot.handle(1, "u", "=HYPERLINK(1)")
    assert brain.seen[1] == [("user", "hi"), ("model", "en:hi")]
    assert bot.handle(1, "u", MENU["en"][2])[0] == TEXT["en"]["location"]
    brain.fail = True
    assert bot.handle(1, "u", "hello?")[0] == TEXT["en"]["error"]
    assert "'=HYPERLINK(1)" in (tmp_path / "log.csv").read_text(encoding="utf-8")


def test_telegram_handlers_register(tmp_path):
    bot = build_bot("123456:TEST", make(tmp_path)[1])
    assert len(bot.message_handlers) == 4 and len(bot.callback_query_handlers) == 1
