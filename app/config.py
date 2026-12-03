from dotenv import load_dotenv
from pydantic_settings import BaseSettings

# Load .env before reading application settings.
load_dotenv()


class Settings(BaseSettings):
    google_client_id: str
    google_client_secret: str
    google_refresh_token: str
    database_url: str
    deepseek_api_key: str
    classifier_model: str = "deepseek-chat"
    agent_model: str = "deepseek-chat"
    poll_interval_seconds: int = 60
    dashboard_username: str = "admin"
    dashboard_password: str = ""


settings = Settings()
