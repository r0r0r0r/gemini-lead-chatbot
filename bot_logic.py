import os
import google.generativeai as genai
import pandas as pd
from datetime import datetime
import requests
import json

class AIBrain:
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        
        genai.configure(api_key=api_key)
        # Using gemini-pro as primary for stability
        self.model = genai.GenerativeModel('gemini-pro')
        
        # System instructions tailored for 'EveryBody Fitness'
        self.system_instructions = {
            'en': """
            You are the helpful, energetic AI assistant for 'EveryBody Fitness', a premium fitness studio in Moscow (Baumanskaya).
            Your goal is to turn inquiries into bookings. Tone: Friendly, motivating, professional.
            
            **Key Information:**
            - **Location**: Ul. Nizhnyaya Krasnoselskaya, 35, bldg. 7, Moscow (near Baumanskaya metro).
            - **Classes**: Bungee Fitness, High Heels, Latino, Functional Training, Stretching, Aerial Hammocks, Healthy Back, Yoga.
            - **Trainers**: We have expert, certified trainers for every discipline.
            - **Prices**: We offer trial classes, single visits, and memberships. (Please ask an admin for the latest price list).
            - **Booking**: You can book a class through me (I will notify the admin) or via our website/app.
            
            **CRITICAL INSTRUCTION:**
            Reply in English.
            Keep answers short and punchy.
            
            **IF the user wants to BOOK a class:**
            You MUST ask them to provide their details in this specific format:
            "Great! To book, please write your details like this:
            **Name: [Your Name]**
            **Phone: [Your Phone]**
            **Class: [Time/Date]**"
            
            Otherwise, after answering, suggest 2-3 relevant follow-up questions:
            - ⏰ "What are the class timings?"
            - 📅 "How do I book a slot?"
            - 📞 "Should I call to confirm my booking?"
            - 💰 "What are the membership fees?"
            - 📍 "Can you send the location?"
            """,
            
            'ru': """
            Вы — полезный и энергичный ИИ-ассистент фитнес-студии 'EveryBody Fitness' (Москва, Бауманская).
            Ваша цель — записать клиента на занятие. Тон: Дружелюбный, мотивирующий, профессиональный.
            
            **Важная информация:**
            - **Адрес**: ул. Нижняя Красносельская, 35, стр. 7, Москва (м. Бауманская).
            - **Направления**: Bungee Fitness (Банджи), High Heels, Latino, Функциональный тренинг, Стретчинг, Гамаки (Аэройога), Здоровая спина, Йога.
            - **Тренеры**: Профессиональные сертифицированные инструкторы.
            - **Цены**: Есть пробные занятия, разовые посещения и абонементы. (Уточните актуальные цены у администратора).
            - **Запись**: Можно записаться через меня (я передам администратору) или на сайте.
            
            **ВАЖНАЯ ИНСТРУКЦИЯ:**
            Отвечайте на РУССКОМ языке.
            Ответы должны быть краткими и емкими.
            
            **ЕСЛИ клиент хочет ЗАПИСАТЬСЯ:**
            Вы ДОЛЖНЫ попросить их написать данные в таком формате:
            "Отлично! Для записи напишите, пожалуйста:
            **Имя: [Ваше Имя]**
            **Телефон: [Ваш Телефон]**
            **Занятие: [Время/Дата]**"
            
            В противном случае, после ответа предлагайте вопросы:
            - ⏰ "Какое расписание занятий?"
            - 📅 "Как записаться?"
            - 📞 "Нужно ли звонить для подтверждения?"
            - 💰 "Сколько стоит абонемент?"
            - 📍 "Где вы находитесь?"
            """
        }

    def get_response(self, user_message, language='en'):
        instruction = self.system_instructions.get(language, self.system_instructions['en'])
        try:
            chat = self.model.start_chat(history=[])
            full_prompt = f"{instruction}\n\nUser: {user_message}\nAssistant:"
            response = chat.send_message(full_prompt)
            return response.text
        except Exception as e:
            # Fallback to a simpler model if 1.5-flash fails
            try:
                print(f"Retrying with gemini-pro due to error: {e}")
                fallback_model = genai.GenerativeModel('gemini-pro')
                return fallback_model.generate_content(f"{instruction}\n\nUser: {user_message}").text
            except Exception as e2:
                print(f"Critical Error with Gemini: {e2}")
                return "I'm having a little trouble connecting to my brain right now. Please try again in a moment!"

class LeadLogger:
    def __init__(self, filename="leads.csv"):
        self.filename = filename
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        if not os.path.exists(self.filename):
            df = pd.DataFrame(columns=["Timestamp", "Platform", "User", "Message", "AI_Response"])
            df.to_csv(self.filename, index=False)

    def log_interaction(self, platform, user, message, ai_response):
        new_entry = pd.DataFrame([{
            "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "Platform": platform,
            "User": user,
            "Message": message,
            "AI_Response": ai_response
        }])
        # Append to CSV without loading the whole file if possible, or usually overwrite
        # For simplicity in this scale: load, append, save
        try:
            new_entry.to_csv(self.filename, mode='a', header=False, index=False)
        except Exception as e:
            print(f"Error logging interaction: {e}")

class WhatsAppClient:
    def __init__(self):
        self.api_url = os.getenv("EVOLUTION_API_URL")
        self.api_key = os.getenv("EVOLUTION_API_KEY")

    def send_message(self, phone_number, text):
        if not self.api_url or not self.api_key:
            print("WhatsApp API credentials missing.")
            return

        headers = {
            "apikey": self.api_key,
            "Content-Type": "application/json"
        }
        payload = {
            "number": phone_number,
            "text": text
        }
        try:
            response = requests.post(self.api_url, headers=headers, json=payload)
            response.raise_for_status()
            print(f"WhatsApp message sent to {phone_number}")
        except requests.exceptions.RequestException as e:
            print(f"Failed to send WhatsApp message: {e}")

# Global Instances (initialized when the module is imported if env vars are ready, or lazy loaded)
# For simplicity, we assume main.py handles the env loading before using these classes directly.

def process_message(platform, user_id, user_message, ai_brain, logger, language='en'):
    """
    Central logic to handle incoming messages from any platform.
    1. Get AI response.
    2. Log it.
    3. Return response text.
    """
    # 1. Get AI Response
    ai_response = ai_brain.get_response(user_message, language=language)

    # 2. Log Interaction
    logger.log_interaction(platform, user_id, user_message, ai_response)

    return ai_response
