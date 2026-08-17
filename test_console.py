import os
import bot_logic
from dotenv import load_dotenv

# Load environment variables (optional, relies on GEMINI_API_KEY)
load_dotenv()

def main():
    print("--- EveryBody Fitness AI Console Tester ---")
    print("This script tests the AI logic without needing Telegram or WhatsApp.")
    
    # Check for Gemini Key
    if not os.getenv("GEMINI_API_KEY"):
        print("\n[!] GEMINI_API_KEY is missing in .env")
        print("You can get a FREE key here: https://aistudio.google.com/app/apikey")
        key = input("Enter your Gemini API Key now to continue: ").strip()
        if key:
            os.environ["GEMINI_API_KEY"] = key
        else:
            print("Cannot proceed without AI Brain. Exiting.")
            return

    try:
        # Initialize AI
        print("\nInitializing AI Brain for EveryBody Fitness...")
        brain = bot_logic.AIBrain()
        logger = bot_logic.LeadLogger(filename="test_leads.csv")
        print("Success! You are now chatting with the bot. Type 'quit' to exit.")
        print("-" * 50)

        while True:
            user_input = input("\nYou: ")
            if user_input.lower() in ['quit', 'exit']:
                break
            
            # Process message
            response = bot_logic.process_message(
                platform="Console",
                user_id="Tester",
                user_message=user_input,
                ai_brain=brain,
                logger=logger
            )
            
            print(f"Bot: {response}")

    except Exception as e:
        print(f"\nError: {e}")

if __name__ == "__main__":
    main()
