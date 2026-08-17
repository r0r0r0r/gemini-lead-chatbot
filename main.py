import os
import telebot
from telebot import types
from dotenv import load_dotenv
import bot_logic
import time

# Load environment variables
load_dotenv()

# Initialize specialized classes from bot_logic
try:
    brain = bot_logic.AIBrain()
    logger = bot_logic.LeadLogger()
    whatsapp_client = bot_logic.WhatsAppClient()
except Exception as e:
    print(f"Critical Error during initialization: {e}")
    exit(1)

# Initialize Telegram Bot
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TELEGRAM_TOKEN:
    print("Error: TELEGRAM_BOT_TOKEN not found in .env")
    exit(1)

bot = telebot.TeleBot(TELEGRAM_TOKEN)

# In-memory storage for user languages (in a real app, use a DB)
user_languages = {}

print("--- EveryBody Fitness AI Chatbot Started (Multi-Language) ---")
print("Listening for Telegram messages...")

def get_language_keyboard():
    markup = types.InlineKeyboardMarkup()
    btn_en = types.InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")
    btn_ru = types.InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")
    markup.add(btn_en, btn_ru)
    return markup

@bot.message_handler(commands=['start', 'language'])
def send_welcome(message):
    bot.send_message(
        message.chat.id, 
        "Welcome to EveryBody Fitness! / Добро пожаловать!\n\nPlease select your language / Пожалуйста, выберите язык:",
        reply_markup=get_language_keyboard()
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith('lang_'))
def callback_language(call):
    lang_code = call.data.split('_')[1]
    user_languages[call.message.chat.id] = lang_code
    
    confirm_msg = "Language set to English! How can I help you today?" if lang_code == 'en' else "Язык установлен на Русский! Чем могу помочь?"
    
    # Delete the button message to clean up chat
    try:
        bot.delete_message(chat_id=call.message.chat.id, message_id=call.message.message_id)
    except:
        pass

    # Send confirmation with the main menu keyboard
    bot.send_message(
        chat_id=call.message.chat.id,
        text=confirm_msg,
        reply_markup=get_main_menu_keyboard(lang_code)
    )

def get_main_menu_keyboard(lang='en'):
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    if lang == 'en':
        btn1 = types.KeyboardButton("📅 Class Schedule")
        btn2 = types.KeyboardButton("💰 Prices")
        btn3 = types.KeyboardButton("📍 Location")
        btn4 = types.KeyboardButton("📝 Book a Class")
    else:
        btn1 = types.KeyboardButton("📅 Расписание")
        btn2 = types.KeyboardButton("💰 Цены")
        btn3 = types.KeyboardButton("📍 Адрес")
        btn4 = types.KeyboardButton("📝 Записаться")
    markup.add(btn1, btn2, btn3, btn4)
    return markup

@bot.message_handler(func=lambda message: True)
def handle_telegram_message(message):
    user_id = message.from_user.username or message.from_user.first_name or "Unknown"
    chat_id = message.chat.id
    user_text = message.text
    
    # Check if language is set
    if chat_id not in user_languages:
        bot.send_message(
            chat_id,
            "Please select your language first / Пожалуйста, сначала выберите язык:",
            reply_markup=get_language_keyboard()
        )
        return

    lang = user_languages[chat_id]
    print(f"Received message from {user_id} ({lang}): {user_text}")
    
    # Process through central logic
    response_text = bot_logic.process_message(
        platform="Telegram",
        user_id=user_id,
        user_message=user_text,
        ai_brain=brain,
        logger=logger,
        language=lang
    )
    
    # Send response back to Telegram with the main menu keyboard
    bot.reply_to(message, response_text, reply_markup=get_main_menu_keyboard(lang))

if __name__ == "__main__":
    try:
        bot.infinity_polling()
    except Exception as e:
        print(f"Bot stopped due to error: {e}")
        time.sleep(5)
