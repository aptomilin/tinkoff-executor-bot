import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    EXECUTOR_SECRET = os.getenv("EXECUTOR_SECRET")
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
    USE_SANDBOX = os.getenv("USE_SANDBOX", "true").lower() == "true"
    TINKOFF_TOKEN = os.getenv("TINKOFF_TOKEN")

    if not EXECUTOR_SECRET:
        raise ValueError("EXECUTOR_SECRET is required")
    if not TINKOFF_TOKEN:
        raise ValueError("TINKOFF_TOKEN is required")

settings = Settings()
