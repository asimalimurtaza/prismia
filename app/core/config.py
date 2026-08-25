import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    PROJECT_NAME: str = "Prismia Enterprise Multi-Agent Recruitment Framework"
    VERSION: str = "2.0.0"
    API_V1_STR: str = "/api/v1"

    # Environment & Database Config
    DEV_MODE: bool = os.getenv("DEV_MODE", "true").lower() == "true"
    POSTGRES_DATABASE_URL: str = os.getenv("POSTGRES_DATABASE_URL", "sqlite:///./prismia.db")
    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://localhost:27017/prismia")

    # AI Models
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "mock_key")
    MODEL: str = os.getenv("MODEL", "llama-3.3-70b-versatile")
    MINI_MODEL: str = os.getenv("MINI_MODEL", "llama-3.1-8b-instant")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

    # Mail Config
    SMTP_EMAIL: str = os.getenv("SMTP_EMAIL", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")


settings = Settings()
