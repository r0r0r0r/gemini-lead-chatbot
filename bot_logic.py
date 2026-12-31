"""Conversation logic, independent of Telegram so it can be tested on its own."""
import csv
import os
import re
from datetime import datetime

from google import genai
from google.genai import types

STUDIO = """Studio: EveryBody Fitness, Moscow (metro Baumanskaya).
Address: Ul. Nizhnyaya Krasnoselskaya, 35, bldg. 7.
Classes: Bungee Fitness, High Heels, Latino, Functional Training, Stretching, Aerial Hammocks, Healthy Back, Yoga.
Trainers: certified trainers for every discipline.
Passes: trial classes, single visits and memberships."""

SYSTEM = {
    "en": f"""You are the friendly, motivating assistant of a fitness studio. Reply in English, briefly.
{STUDIO}
Never invent prices, class times or trainer names: say an administrator will confirm them.
To book, tell the user to press "📝 Book a Class". Do not collect personal details yourself.""",
    "ru": f"""Ты дружелюбный и мотивирующий ассистент фитнес-студии. Отвечай по-русски, кратко.
{STUDIO}
Не придумывай цены, расписание и имена тренеров: скажи, что их подтвердит администратор.
Для записи попроси нажать «📝 Записаться». Сам личные данные не собирай.""",
}

MENU = {
    "en": ["📅 Class Schedule", "💰 Prices", "📍 Location", "📝 Book a Class"],
    "ru": ["📅 Расписание", "💰 Цены", "📍 Адрес", "📝 Записаться"],
}

TEXT = {
    "en": {
        "ready": "Language set to English. How can I help?",
        "schedule": "Class times change weekly. Press 📝 Book a Class and an administrator will confirm a time.",
        "prices": "We offer trial classes, single visits and memberships. An administrator will confirm current prices.",
        "location": "Ul. Nizhnyaya Krasnoselskaya, 35, bldg. 7, Moscow (metro Baumanskaya).",
        "name": "Let's book you in. What is your name? (/cancel to stop)",
        "phone": "Thanks! What phone number can we reach you on?",
        "bad_phone": "That doesn't look like a phone number. Please send 7 to 15 digits, for example +7 900 123-45-67.",
        "class": "Which class, and what day or time suits you?",
        "booked": "Done! Your request is saved and an administrator will contact you to confirm.",
        "cancelled": "Booking cancelled.",
        "text_only": "Please send that as text.",
        "error": "I can't answer that right now. Please try again, or press 📝 Book a Class and an administrator will help.",
    },
    "ru": {
        "ready": "Выбран русский язык. Чем могу помочь?",
        "schedule": "Расписание меняется каждую неделю. Нажмите «📝 Записаться», и администратор подтвердит время.",
        "prices": "Есть пробные занятия, разовые посещения и абонементы. Актуальные цены подтвердит администратор.",
        "location": "ул. Нижняя Красносельская, 35, стр. 7, Москва (м. Бауманская).",
        "name": "Давайте запишем вас. Как вас зовут? (/cancel для отмены)",
        "phone": "Спасибо! По какому номеру телефона с вами связаться?",
        "bad_phone": "Это не похоже на номер телефона. Пришлите от 7 до 15 цифр, например +7 900 123-45-67.",
        "class": "Какое занятие и в какой день или время вам удобно?",
        "booked": "Готово! Заявка сохранена, администратор свяжется с вами для подтверждения.",
        "cancelled": "Запись отменена.",
        "text_only": "Пожалуйста, напишите это текстом.",
        "error": "Сейчас не могу ответить. Попробуйте ещё раз или нажмите «📝 Записаться», и администратор поможет.",
    },
}


class AIBrain:
    def __init__(self, api_key=None, model=None):
        api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set (see .env.example)")
        self.client = genai.Client(api_key=api_key)
        self.model = model or os.getenv("GEMINI_MODEL") or "gemini-flash-latest"

    def reply(self, history, message, language):
        chat = self.client.chats.create(
            model=self.model,
            config=types.GenerateContentConfig(system_instruction=SYSTEM[language]),
            history=[types.Content(role=r, parts=[types.Part(text=t)]) for r, t in history],
        )
        text = chat.send_message(message).text
        if not text:
            raise RuntimeError("empty response from Gemini")
        return text


def _safe(value):
    """Stop spreadsheet apps from running user text as a formula."""
    value = str(value)
    return "'" + value if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


class CsvLog:
    def __init__(self, filename, header):
        self.filename, self.header = filename, header

    def add(self, *row):
        new = not os.path.exists(self.filename) or os.path.getsize(self.filename) == 0
        with open(self.filename, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if new:
                writer.writerow(self.header)
            writer.writerow([datetime.now().isoformat(sep=" ", timespec="seconds"), *map(_safe, row)])


class Assistant:
    """Keeps each chat's language, history and booking progress (in memory)."""

    HISTORY = 12  # messages of context sent to Gemini

    def __init__(self, brain, log_file="leads.csv", bookings_file="bookings.csv"):
        self.brain = brain
        self.log = CsvLog(log_file, ["Timestamp", "Platform", "User", "Message", "AI_Response"])
        self.bookings = CsvLog(bookings_file, ["Timestamp", "User", "Name", "Phone", "Class"])
        self.languages, self.histories, self.drafts = {}, {}, {}

    def set_language(self, chat_id, language):
        self.languages[chat_id] = language if language in TEXT else "en"
        self.drafts.pop(chat_id, None)
        return TEXT[self.languages[chat_id]]["ready"]

    def cancel(self, chat_id):
        self.drafts.pop(chat_id, None)
        return TEXT[self.languages.get(chat_id, "en")]["cancelled"]

    def handle(self, chat_id, user, message):
        """Return (reply, booking). booking is a dict only when one was just completed."""
        language = self.languages.get(chat_id, "en")
        text, booking = TEXT[language], None
        message = message.strip()
        schedule, prices, location, book = MENU[language]
        draft = self.drafts.get(chat_id)

        if message == book or re.fullmatch(r"(?i)\s*(book|записаться)\s*", message):
            self.drafts[chat_id] = {}
            reply = text["name"]
        elif message in (schedule, prices, location):
            self.drafts.pop(chat_id, None)
            reply = text[{schedule: "schedule", prices: "prices", location: "location"}[message]]
        elif draft is not None:
            if "name" not in draft:
                draft["name"], reply = message[:100], text["phone"]
            elif "phone" not in draft:
                digits = re.sub(r"\D", "", message)
                if 7 <= len(digits) <= 15 and re.fullmatch(r"\+?[\d\s()\-.]+", message):
                    draft["phone"], reply = message, text["class"]
                else:
                    reply = text["bad_phone"]
            else:
                booking = {**draft, "class": message[:200]}
                self.bookings.add(user, booking["name"], booking["phone"], booking["class"])
                del self.drafts[chat_id]
                reply = text["booked"]
        else:
            history = self.histories.get(chat_id, [])
            try:
                reply = self.brain.reply(history, message, language)
                self.histories[chat_id] = (history + [("user", message), ("model", reply)])[-self.HISTORY:]
            except Exception as error:  # network, quota or model errors must not crash the bot
                print(f"Gemini error: {error}")
                reply = text["error"]

        self.log.add("Telegram", user, message, reply)
        return reply, booking
