from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from app.config import settings


def create_model(model_name: str) -> OpenAIChatModel:
    provider = OpenAIProvider(
        base_url="https://api.deepseek.com",
        api_key=settings.deepseek_api_key,
    )
    return OpenAIChatModel(model_name, provider=provider)
