import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    APP_NAME = os.getenv("APP_NAME", "API Change Guard")
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "5000"))

    SUPABASE_URL = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

    OLLAMA_BASE_URL = os.getenv(
        "OLLAMA_BASE_URL",
        "http://localhost:11434"
    )

    OLLAMA_MODEL = os.getenv(
        "OLLAMA_MODEL",
        "qwen2.5-coder:3b"
    )

    GITHUB_WEBHOOK_SECRET = os.getenv(
        "GITHUB_WEBHOOK_SECRET",
        ""
    )

    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB ZIP upload limit
    MAX_SOURCE_FILES = 2000
    MAX_EXTRACTED_SIZE = 50 * 1024 * 1024  # 50 MB extracted limit