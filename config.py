import os
from dotenv import load_dotenv
load_dotenv()
KEY = os.getenv("OPENAI_API_KEY", "").strip()
if KEY == "your_api_key_here": KEY = ""
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
EMBED = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
DB_URL = os.getenv("DATABASE_URL", "sqlite:///study_assistant.db")
MAX_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))
