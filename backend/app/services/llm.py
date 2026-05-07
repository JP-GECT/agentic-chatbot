"""Provider-neutral LLM and embedding model helpers."""

from typing import Any

from app.config import Settings, get_settings


def get_chat_model(settings: Settings | None = None) -> Any:
    """Return the configured chat model."""

    settings = settings or get_settings()

    if settings.llm_provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            base_url=settings.ollama_base_url,
            model=settings.ollama_chat_model,
        )

    if settings.llm_provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            api_key=settings.openai_api_key,
            model=settings.openai_chat_model,
        )

    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")


def get_embedding_model(settings: Settings | None = None) -> Any:
    """Return the configured embedding model."""

    settings = settings or get_settings()

    if settings.llm_provider == "ollama":
        from langchain_ollama import OllamaEmbeddings

        return OllamaEmbeddings(
            base_url=settings.ollama_base_url,
            model=settings.ollama_embedding_model,
        )

    if settings.llm_provider == "openai":
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(
            api_key=settings.openai_api_key,
            model=settings.openai_embedding_model,
        )

    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")
