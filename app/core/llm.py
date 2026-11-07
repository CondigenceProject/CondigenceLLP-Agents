import logging
from typing import Optional, List
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI
from app.config import settings

logger = logging.getLogger("condigence.core.llm")


def get_llm(temperature: float = 0.2, streaming: bool = False) -> Optional[BaseChatModel]:
    """
    Factory with automated multi-tier failover (F10):
    Primary provider -> Secondary fallback (e.g. Groq -> Gemini -> OpenAI).
    Prevents 429 rate limit stalls when running intensive multi-agent loops.
    """
    provider = settings.LLM_PROVIDER.lower().strip()

    models: List[BaseChatModel] = []

    # 1. Groq Model (Fastest)
    if settings.GROQ_API_KEY and settings.GROQ_API_KEY != "mock_key":
        try:
            groq_llm = ChatOpenAI(
                base_url="https://api.groq.com/openai/v1",
                api_key=settings.GROQ_API_KEY,
                model=settings.GROQ_MODEL,
                temperature=temperature,
                streaming=streaming,
                max_retries=1,
                timeout=15.0
            )
            models.append(("groq", groq_llm))
        except Exception as e:
            logger.warning(f"Failed to initialize Groq client: {e}")

    # 2. Google Gemini Model (High Quota)
    if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY != "mock_key":
        try:
            gemini_llm = ChatOpenAI(
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
                api_key=settings.GEMINI_API_KEY,
                model=settings.GEMINI_MODEL,
                temperature=temperature,
                streaming=streaming,
                max_retries=1,
                timeout=15.0
            )
            models.append(("gemini", gemini_llm))
        except Exception as e:
            logger.warning(f"Failed to initialize Gemini client: {e}")

    # 3. OpenAI Model (Production Standard)
    if settings.OPENAI_API_KEY and settings.OPENAI_API_KEY != "mock_key":
        try:
            openai_llm = ChatOpenAI(
                api_key=settings.OPENAI_API_KEY,
                model=settings.OPENAI_MODEL,
                temperature=temperature,
                streaming=streaming,
                max_retries=1,
                timeout=15.0
            )
            models.append(("openai", openai_llm))
        except Exception as e:
            logger.warning(f"Failed to initialize OpenAI client: {e}")

    if not models:
        # Fallback to default mock if no live keys
        logger.warning("No live LLM API keys provided; falling back to mock provider.")
        return ChatOpenAI(api_key="mock_key", model="gpt-4o", temperature=temperature)

    # Sort based on preferred settings.LLM_PROVIDER
    sorted_models = []
    preferred = [m for name, m in models if name == provider]
    others = [m for name, m in models if name != provider]
    all_ordered = preferred + others

    primary = all_ordered[0]
    fallbacks = all_ordered[1:]

    if fallbacks:
        logger.info(f"Configuring resilient LLM with primary [{provider}] and {len(fallbacks)} failover provider(s).")
        return primary.with_fallbacks(fallbacks)

    return primary
