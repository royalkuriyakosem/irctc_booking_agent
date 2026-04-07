import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings:
    PROJECT_NAME: str = "Booking Agent"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    NETRA_API_KEY: str = os.getenv("NETRA_API_KEY", "mock_key")
    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")
    LITELLM_API_KEY: str | None = os.getenv("LITELLM_API_KEY")
    DEBUG_MODE: bool = True
    NETRA_OTLP_ENDPOINT: str | None = os.getenv("NETRA_OTLP_ENDPOINT")

settings = Settings()
