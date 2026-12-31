# EveryBody Fitness enquiry bot

Telegram bot that answers enquiries in English and Russian with Google Gemini, takes bookings step by step and logs conversations to CSV.

```
pip install -r requirements.txt
copy .env.example .env    # then add your two keys
python main.py
```

- Conversations are logged to `leads.csv`, bookings to `bookings.csv`. Both hold personal data and are git-ignored.
- Set `ADMIN_CHAT_ID` to get a Telegram message for each booking.
- Language and chat history are kept in memory and reset on restart.
- Tests: `pip install pytest`, then `python -m pytest`.
