"""Builds the chat model from settings (local Llama 3 via Ollama, or GPT-4o)."""

from __future__ import annotations

from langchain_core.language_models import BaseChatModel

from rag.config import RagSettings


def build_chat_model(settings: RagSettings) -> BaseChatModel:
    if settings.llm_provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key, temperature=0)
    if settings.llm_provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(model=settings.ollama_model, base_url=settings.ollama_base_url, temperature=0)
    raise ValueError(f"Unknown RAG_LLM_PROVIDER: {settings.llm_provider}")
