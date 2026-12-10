# from dotenv import load_dotenv
# from pydantic import AliasChoices, Field
# from pydantic_settings import BaseSettings

# # Load .env before reading application settings.
# load_dotenv()


# class Settings(BaseSettings):
#     google_client_id: str
#     google_client_secret: str
#     google_refresh_token: str = ""
#     google_redirect_uri: str = ""
#     google_token_encryption_key: str = ""
#     database_url: str = ""
#     deepseek_api_key: str = Field(
#         default="",
#         validation_alias=AliasChoices("DEEPSEEK_API_KEY", "ANTHROPIC_API_KEY"),
#     )
#     classifier_model: str = "deepseek-chat"
#     agent_model: str = "deepseek-chat"
#     poll_interval_seconds: int = 60
#     dashboard_username: str = "admin"
#     dashboard_password: str = ""


# settings = Settings()

from dotenv import load_dotenv
from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings

# Load .env before reading application settings.
load_dotenv()


class Settings(BaseSettings):
    google_client_id: str
    google_client_secret: str
    google_refresh_token: str = ""
    google_redirect_uri: str = ""
    google_token_encryption_key: str = ""
    database_url: str = ""
    gemini_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    )
    classifier_model: str = "anthropic:claude-haiku-5-5"
    agent_model: str = "anthropic:claude-haiku-5-5"
    poll_interval_seconds: int = 60
    dashboard_username: str = "admin"
    dashboard_password: str = ""


settings = Settings()
