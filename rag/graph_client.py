"""Thin read-only Neo4j wrapper used by the RAG chain."""

from __future__ import annotations

from typing import Any, Protocol

from rag.config import RagSettings


class QueryError(RuntimeError):
    """Neo4j refused the query itself (syntax, types, unknown function).

    Connection and auth failures are not wrapped: they still reach the API as 503.
    """


class GraphReader(Protocol):
    def run(self, query: str) -> list[dict[str, Any]]: ...


def is_statement_error(exc: BaseException) -> bool:
    """True for errors about the query text, e.g. Neo.ClientError.Statement.SyntaxError."""
    code = getattr(exc, "code", None) or ""
    return code.startswith("Neo.ClientError.Statement.")


class Neo4jReader:
    def __init__(self, settings: RagSettings) -> None:
        from neo4j import GraphDatabase

        self._driver = GraphDatabase.driver(
            settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
        )

    def run(self, query: str) -> list[dict[str, Any]]:
        from neo4j.exceptions import ClientError

        # READ access mode: the database also refuses writes, as a second guard.
        try:
            with self._driver.session(default_access_mode="READ") as session:
                return session.run(query).data()
        except ClientError as exc:
            if is_statement_error(exc):
                raise QueryError(str(exc)) from exc
            raise

    def close(self) -> None:
        self._driver.close()
