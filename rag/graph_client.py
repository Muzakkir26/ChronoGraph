"""Thin read-only Neo4j wrapper used by the RAG chain."""

from __future__ import annotations

from typing import Any, Protocol

from rag.config import RagSettings


class GraphReader(Protocol):
    def run(self, query: str) -> list[dict[str, Any]]: ...


class Neo4jReader:
    def __init__(self, settings: RagSettings) -> None:
        from neo4j import GraphDatabase

        self._driver = GraphDatabase.driver(
            settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
        )

    def run(self, query: str) -> list[dict[str, Any]]:
        # READ access mode: the database also refuses writes, as a second guard.
        with self._driver.session(default_access_mode="READ") as session:
            return session.run(query).data()

    def close(self) -> None:
        self._driver.close()
