import telebot
import os
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
print(f"Testing Token: '{TOKEN}'")

try:
    bot = telebot.TeleBot(TOKEN)
    info = bot.get_me()
    print(f"Success! Bot Name: {info.first_name}")
    print(f"Bot Username: {info.username}")
except Exception as e:
    print(f"Error: {e}")
