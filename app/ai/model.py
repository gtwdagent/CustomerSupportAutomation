from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from app.config import settings


def create_model(model_name: str) -> OpenAIChatModel:
    if not settings.deepseek_api_key:
        raise ValueError("DEEPSEEK_API_KEY is required to use AI features.")

    provider = OpenAIProvider(
        base_url="https://api.deepseek.com",
        api_key=settings.deepseek_api_key,
    )
    return OpenAIChatModel(model_name, provider=provider)
