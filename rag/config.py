"""Settings for the RAG engine, read from environment variables (.env)."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class RagSettings:
    llm_provider: str = "ollama"  # "ollama" or "openai"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"
    openai_model: str = "gpt-4o"
    openai_api_key: str = ""
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "password"
    max_rows: int = 50

    @classmethod
    def from_env(cls) -> "RagSettings":
        try:
            from dotenv import load_dotenv

            load_dotenv()
        except ImportError:
            pass

        api_key = os.getenv("OPENAI_API_KEY", "")
        provider = os.getenv("RAG_LLM_PROVIDER") or ("openai" if api_key else "ollama")
        return cls(
            llm_provider=provider.lower(),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", cls.ollama_base_url),
            ollama_model=os.getenv("OLLAMA_MODEL", cls.ollama_model),
            openai_model=os.getenv("OPENAI_MODEL", cls.openai_model),
            openai_api_key=api_key,
            neo4j_uri=os.getenv("NEO4J_URI", cls.neo4j_uri),
            neo4j_user=os.getenv("NEO4J_USER", cls.neo4j_user),
            neo4j_password=os.getenv("NEO4J_PASSWORD", cls.neo4j_password),
            max_rows=int(os.getenv("RAG_MAX_ROWS", str(cls.max_rows))),
        )
