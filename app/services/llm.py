import logging
from functools import lru_cache
from typing import Any
from app.config import settings

logger = logging.getLogger(__name__)


class GeminiClientWrapper:
    """Wrapper using official google.genai SDK for structured LLM execution."""

    def __init__(self):
        from google import genai
        self.client = genai.Client(api_key=settings.google_api_key)
        self.model = settings.gemini_chat_model

    async def generate(self, prompt: str, response_schema: Any = None) -> str:
        from google import genai
        config = genai.types.GenerateContentConfig()
        if response_schema:
            config.response_mime_type = "application/json"
            config.response_schema = response_schema

        response = await self.client.aio.models.generate_content(
            model=self.model,
            contents=prompt,
            config=config,
        )
        return response.text


@lru_cache(maxsize=1)
def get_llm():
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=settings.gemini_chat_model,
            google_api_key=settings.google_api_key,
            temperature=0.1,
        )
    except ImportError:
        logger.warning("langchain_google_genai not installed; using GeminiClientWrapper fallback.")
        return GeminiClientWrapper()
