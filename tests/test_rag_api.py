"""Tests for the /ask HTTP routes and the per-conversation session store.

A fake chat model answers in order, so no Neo4j or LLM is needed.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from rag.api import build_router
from rag.chain import ChatSession, TemporalQAChain
from rag.sessions import InvalidConversationId, SessionStore

AWS_AGAINST = (
    "MATCH (p:Person)-[r:ARGUED_AGAINST]->(t:Technology {id: 'aws'}) "
    "RETURN p.name AS fact, r.timestamp AS timestamp, r.source_id AS source_id "
    "ORDER BY timestamp LIMIT 10"
)
ROWS = [
    {"fact": "Engineer_A raised AWS cost", "timestamp": "2023-03-14T10:00:00Z",
     "source_id": "slack-1042", "text": "Our AWS bill doubled"},
]
ANSWER = "Engineer_A argued against AWS on 2023-03-14 because of cost [slack-1042]."


class FakeGraph:
    def __init__(self, rows):
        self.rows = rows
        self.queries: list[str] = []

    def run(self, query):
        self.queries.append(query)
        return self.rows


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def make_store(responses, rows=ROWS, **kwargs):
    graph = FakeGraph(rows)
    chain = TemporalQAChain(FakeListChatModel(responses=responses), graph)
    return SessionStore(lambda: ChatSession(chain), **kwargs), graph


def make_client(store: SessionStore) -> TestClient:
    app = FastAPI()
    app.include_router(build_router(store))
    return TestClient(app)


# --- session store ---------------------------------------------------------------

def test_store_creates_id_and_keeps_memory_per_conversation() -> None:
    store, _ = make_store([AWS_AGAINST, ANSWER, AWS_AGAINST, ANSWER])
    first_id, _ = store.ask("Who argued against AWS?")
    other_id, _ = store.ask("Who argued against AWS?", "other")
    assert first_id != other_id and len(store) == 2
    assert first_id in store and "other" in store


def test_store_rejects_bad_ids() -> None:
    store, _ = make_store([])
    for bad in ["", "has space", "x" * 65, "../etc"]:
        with pytest.raises(InvalidConversationId):
            store.ask("Who argued against AWS?", bad)
    assert len(store) == 0


def test_store_expires_idle_conversations() -> None:
    clock = Clock()
    store, _ = make_store([AWS_AGAINST, ANSWER], ttl_seconds=60, clock=clock)
    store.ask("Who argued against AWS?", "c1")
    clock.now = 61
    assert "c1" not in store and len(store) == 0


def test_store_drops_least_recently_used() -> None:
    store, _ = make_store([AWS_AGAINST, ANSWER] * 3, max_sessions=2)
    store.ask("Who argued against AWS?", "a")
    store.ask("Who argued against AWS?", "b")
    store.ask("Who argued against AWS?", "c")
    assert "a" not in store and "b" in store and "c" in store


def test_store_reset() -> None:
    store, _ = make_store([AWS_AGAINST, ANSWER])
    store.ask("Who argued against AWS?", "c1")
    assert store.reset("c1") is True
    assert store.reset("c1") is False


def test_store_validates_limits() -> None:
    with pytest.raises(ValueError):
        make_store([], max_sessions=0)
    with pytest.raises(ValueError):
        make_store([], ttl_seconds=0)


# --- HTTP routes -----------------------------------------------------------------

def test_ask_returns_cited_answer_and_timeline() -> None:
    store, graph = make_store([AWS_AGAINST, ANSWER])
    body = make_client(store).post("/ask", json={"question": "Who argued against AWS?"}).json()

    assert body["conversation_id"]
    assert body["answer"] == ANSWER
    assert body["citations"] == ["slack-1042"]
    assert body["error"] is None
    assert body["cypher"] == graph.queries[0]
    assert body["timeline"] == [{
        "date": "2023-03-14",
        "timestamp": "2023-03-14T10:00:00Z",
        "fact": "Engineer_A raised AWS cost",
        "source_id": "slack-1042",
        "text": "Our AWS bill doubled",
        "citation_number": 1,
    }]


def test_follow_up_uses_same_conversation() -> None:
    store, graph = make_store([
        AWS_AGAINST, ANSWER,
        "Why did Engineer_A argue against AWS?", AWS_AGAINST, ANSWER,
    ])
    client = make_client(store)
    cid = client.post("/ask", json={"question": "Who argued against AWS?"}).json()["conversation_id"]
    body = client.post("/ask", json={"question": "Why did they?", "conversation_id": cid}).json()

    assert body["conversation_id"] == cid
    assert body["question"] == "Why did they?"
    assert body["standalone_question"] == "Why did Engineer_A argue against AWS?"
    assert len(graph.queries) == 2


def test_rejected_cypher_is_reported_not_raised() -> None:
    store, graph = make_store(["MATCH (n) DETACH DELETE n"])
    response = make_client(store).post("/ask", json={"question": "Delete everything"})
    body = response.json()
    assert response.status_code == 200
    assert body["error"].startswith("Rejected query")
    assert body["cypher"] is None and body["citations"] == []
    assert graph.queries == []


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"question": ""},
        {"question": "   "},
        {"question": "x" * 1001},
        {"question": "Who argued against AWS?", "conversation_id": "bad id"},
    ],
)
def test_ask_validates_input(payload) -> None:
    store, graph = make_store([])
    assert make_client(store).post("/ask", json=payload).status_code == 422
    assert graph.queries == []


def test_delete_conversation() -> None:
    store, _ = make_store([AWS_AGAINST, ANSWER])
    client = make_client(store)
    cid = client.post("/ask", json={"question": "Who argued against AWS?"}).json()["conversation_id"]
    assert client.delete(f"/conversations/{cid}").status_code == 204
    assert client.delete(f"/conversations/{cid}").status_code == 404
