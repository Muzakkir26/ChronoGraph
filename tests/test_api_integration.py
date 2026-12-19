"""The FastAPI app with the RAG routes mounted: lazy store, 503s and CORS.

No Neo4j or LLM is needed; stores are fakes or factories that fail on purpose.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from api.main import app
from rag.api import build_router
from rag.chain import ChatSession, TemporalQAChain
from rag.sessions import SessionStore

CYPHER = (
    "MATCH (p:Person)-[r:ARGUED_AGAINST]->(t:Technology {id: 'aws'}) "
    "RETURN p.name AS fact, r.timestamp AS timestamp, r.source_id AS source_id "
    "ORDER BY timestamp LIMIT 10"
)
ROWS = [{"fact": "Engineer_A raised AWS cost", "timestamp": "2023-03-14T10:00:00Z",
         "source_id": "slack-1042", "text": "Our AWS bill doubled"}]
ANSWER = "Engineer_A argued against AWS on 2023-03-14 because of cost [slack-1042]."


class FakeGraph:
    def __init__(self, rows=ROWS, error: Exception | None = None):
        self.rows, self.error = rows, error

    def run(self, query):
        if self.error:
            raise self.error
        return self.rows


def store_with(graph) -> SessionStore:
    chain = TemporalQAChain(FakeListChatModel(responses=[CYPHER, ANSWER]), graph)
    return SessionStore(lambda: ChatSession(chain))


def client_for(source) -> TestClient:
    test_app = FastAPI()
    test_app.include_router(build_router(source))
    return TestClient(test_app)


# --- lazy factory ----------------------------------------------------------------

def test_factory_is_not_called_until_first_request():
    calls = []

    def factory():
        calls.append(1)
        return store_with(FakeGraph())

    client = client_for(factory)
    assert calls == []
    body = client.post("/ask", json={"question": "Who argued against AWS?"}).json()
    assert body["citations"] == ["slack-1042"]
    assert calls == [1]


def test_factory_failure_returns_503_not_500():
    def factory():
        raise ValueError("Unknown RAG_LLM_PROVIDER: nope")

    client = client_for(factory)
    response = client.post("/ask", json={"question": "Who argued against AWS?"})
    assert response.status_code == 503
    assert "Unknown RAG_LLM_PROVIDER" in response.json()["detail"]
    assert client.delete("/conversations/abc").status_code == 503


def test_factory_failure_is_retried_on_next_request():
    state = {"ready": False}

    def factory():
        if not state["ready"]:
            raise RuntimeError("neo4j not configured")
        return store_with(FakeGraph())

    client = client_for(factory)
    assert client.post("/ask", json={"question": "q?"}).status_code == 503
    state["ready"] = True
    assert client.post("/ask", json={"question": "Who argued against AWS?"}).status_code == 200


def test_unreachable_graph_returns_503():
    client = client_for(store_with(FakeGraph(error=ConnectionError("refused"))))
    response = client.post("/ask", json={"question": "Who argued against AWS?"})
    assert response.status_code == 503
    assert "ConnectionError" in response.json()["detail"]


def test_neo4j_service_unavailable_returns_503():
    exceptions = pytest.importorskip("neo4j.exceptions")
    ServiceUnavailable = exceptions.ServiceUnavailable

    client = client_for(store_with(FakeGraph(error=ServiceUnavailable("down"))))
    assert client.post("/ask", json={"question": "Who argued against AWS?"}).status_code == 503


# --- the real app ------------------------------------------------------------------

def test_app_mounts_rag_routes():
    paths = set(app.openapi()["paths"])
    assert {"/health", "/ask", "/conversations/{conversation_id}"} <= paths


def test_app_health_works_without_engine():
    assert TestClient(app).get("/health").status_code == 200


def test_app_rejects_blank_question_before_building_engine():
    response = TestClient(app).post("/ask", json={"question": ""})
    assert response.status_code == 422


def test_cors_allows_frontend_origin():
    response = TestClient(app).options(
        "/ask",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cors_blocks_unknown_origin():
    response = TestClient(app).options(
        "/ask",
        headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in response.headers
