import os
import sys

import telebot
from dotenv import load_dotenv
from telebot import types

from bot_logic import MENU, TEXT, AIBrain, Assistant

LANGUAGE_PROMPT = "Welcome to EveryBody Fitness! / Добро пожаловать!\nPlease choose a language / Выберите язык:"


def language_keyboard():
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🇬🇧 English", callback_data="lang_en"),
               types.InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru"))
    return markup


def menu_keyboard(language):
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add(*(types.KeyboardButton(label) for label in MENU[language]))
    return markup


def build_bot(token, assistant, admin_chat_id=None):
    bot = telebot.TeleBot(token)

    def user_name(message):
        return message.from_user.username or message.from_user.first_name or "Unknown"

    @bot.message_handler(commands=["start", "language"])
    def start(message):
        bot.send_message(message.chat.id, LANGUAGE_PROMPT, reply_markup=language_keyboard())

    @bot.message_handler(commands=["cancel"])
    def cancel(message):
        bot.send_message(message.chat.id, assistant.cancel(message.chat.id))

    @bot.callback_query_handler(func=lambda call: call.data.startswith("lang_"))
    def choose_language(call):
        bot.answer_callback_query(call.id)
        chat_id = call.message.chat.id
        reply = assistant.set_language(chat_id, call.data.split("_", 1)[1])
        bot.send_message(chat_id, reply, reply_markup=menu_keyboard(assistant.languages[chat_id]))

    @bot.message_handler(content_types=["text"])
    def on_text(message):
        chat_id = message.chat.id
        if chat_id not in assistant.languages:
            bot.send_message(chat_id, LANGUAGE_PROMPT, reply_markup=language_keyboard())
            return
        bot.send_chat_action(chat_id, "typing")
        reply, booking = assistant.handle(chat_id, user_name(message), message.text)
        bot.send_message(chat_id, reply, reply_markup=menu_keyboard(assistant.languages[chat_id]))
        if booking and admin_chat_id:
            try:
                bot.send_message(admin_chat_id, f"New booking from @{user_name(message)}\n"
                                 f"Name: {booking['name']}\nPhone: {booking['phone']}\nClass: {booking['class']}")
            except Exception as error:
                print(f"Could not notify the admin: {error}")

    @bot.message_handler(content_types=["photo", "voice", "video", "document", "sticker", "audio", "contact", "location"])
    def not_text(message):
        bot.send_message(message.chat.id, TEXT[assistant.languages.get(message.chat.id, "en")]["text_only"])

    return bot


def main():
    load_dotenv()
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        sys.exit("TELEGRAM_BOT_TOKEN is not set (see .env.example)")
    try:
        assistant = Assistant(AIBrain())
    except ValueError as error:
        sys.exit(str(error))
    bot = build_bot(token, assistant, os.getenv("ADMIN_CHAT_ID"))
    print("EveryBody Fitness bot is running. Press Ctrl+C to stop.")
    bot.infinity_polling()


if __name__ == "__main__":
    main()
