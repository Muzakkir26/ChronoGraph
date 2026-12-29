"""The original message sent with each citation, for the chat's citation card.

The live test at the bottom needs Neo4j (RUN_NEO4J_TESTS=1).
"""

from __future__ import annotations

import os

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from rag.api import build_router
from rag.chain import ChatSession, TemporalQAChain
from rag.graph_client import QueryError
from rag.messages import messages_from_rows, messages_query
from rag.sessions import SessionStore

# This query returns no message text, as an LLM-written one may.
CYPHER = (
    "MATCH (p:Person)-[r:ARGUED_AGAINST]->(t:Technology {id: 'aws'}) "
    "RETURN p.name AS fact, r.timestamp AS timestamp, r.source_id AS source_id LIMIT 10"
)
FACTS = [{"fact": "Engineer_A argued against AWS", "timestamp": "2023-03-14T10:00:00Z", "source_id": "slack-1"}]
ANSWER = "The AWS bill doubled [slack-1]."


def message_row(**changes) -> dict:
    return {
        "id": "slack-1", "source": "slack", "channel_or_repo": "#infra", "author": "Engineer_A",
        "timestamp": "2023-03-14T10:00:00Z", "text": "Our AWS bill doubled in March.",
        "url": "https://mock-slack.local/archives/C01/p1", **changes,
    }


class FakeGraph:
    """Answers the message query with message rows and any other query with facts."""

    def __init__(self, messages=None, facts=FACTS, error: Exception | None = None) -> None:
        self.messages = [message_row()] if messages is None else messages
        self.facts, self.error = facts, error
        self.message_queries: list[str] = []

    def run(self, query: str):
        if "channel_or_repo" not in query:
            return self.facts
        self.message_queries.append(query)
        if self.error:
            raise self.error
        return self.messages


def make_chain(graph: FakeGraph, answer: str = ANSWER, **kwargs) -> TemporalQAChain:
    llm = FakeListChatModel(responses=[CYPHER, answer])
    return TemporalQAChain(llm, graph, **{"include_messages": True, **kwargs})


def only(**changes):
    return next(iter(messages_from_rows([message_row(**changes)]).values()))


def test_labels_name_the_channel_ticket_or_pull_request() -> None:
    assert only().label == "Slack #infra, 14 Mar"
    assert only(source="jira", channel_or_repo="OPS-212").label == "Jira OPS-212"
    pull = "https://github.com/org/platform/pull/88"
    assert only(source="github", channel_or_repo="org/platform", url=pull).label == "GitHub PR #88"
    assert only(source="github", channel_or_repo="org/platform", url=None).label == "GitHub org/platform"


@pytest.mark.parametrize("url", ["javascript:alert(1)", "data:text/html,x", "", None, 7])
def test_only_web_links_are_passed_on(url) -> None:
    assert only(url=url).url is None


@pytest.mark.parametrize("changes", [{"text": None}, {"author": ""}, {"timestamp": None}, {"source": "email"}])
def test_incomplete_messages_are_skipped(changes) -> None:
    assert messages_from_rows([message_row(**changes)]) == {}


def test_unsafe_source_ids_never_reach_the_query() -> None:
    query = messages_query(["slack-1", "x'] DETACH DELETE m //", None, "slack-1"])
    assert "m.id IN ['slack-1']" in query and "DELETE" not in query
    assert messages_query(["it's"]) is None


def test_source_gets_the_stored_text_and_highlights() -> None:
    without = make_chain(FakeGraph(), include_messages=False).ask("Who argued against AWS?").sources[0]
    assert (without.text, without.highlights, without.message) == (None, [], None)

    source = make_chain(FakeGraph()).ask("Who argued against AWS?").sources[0]
    assert source.text == "Our AWS bill doubled in March."
    assert [source.text[h.start : h.end] for h in source.highlights] == ["AWS bill doubled"]
    assert source.message.author == "Engineer_A"


def test_stored_text_replaces_the_text_the_llm_query_returned() -> None:
    graph = FakeGraph(facts=[{**FACTS[0], "text": "AWS"}])
    source = make_chain(graph).ask("Who argued against AWS?").sources[0]
    assert source.text == "Our AWS bill doubled in March."


@pytest.mark.parametrize("broken", [{"messages": []}, {"error": QueryError("bad query")}])
def test_answer_survives_without_the_message(broken) -> None:
    graph = FakeGraph(facts=[{**FACTS[0], "text": "AWS bill doubled"}], **broken)
    result = make_chain(graph).ask("Who argued against AWS?")
    assert result.answer == ANSWER and result.error is None
    assert result.sources[0].message is None
    assert result.sources[0].text == "AWS bill doubled" and result.sources[0].highlights


def test_no_citations_means_no_extra_query() -> None:
    graph = FakeGraph()
    result = make_chain(graph, "One engineer did.").ask("Who argued against AWS?")
    assert result.sources == [] and graph.message_queries == []


def ask_over_http(graph: FakeGraph) -> dict:
    chain = make_chain(graph)
    app = FastAPI()
    app.include_router(build_router(SessionStore(lambda: ChatSession(chain))))
    return TestClient(app).post("/ask", json={"question": "Who argued against AWS?"}).json()


def test_ask_route_returns_the_citation_card() -> None:
    assert ask_over_http(FakeGraph())["sources"][0]["citation"] == {
        "id": "slack-1",
        "source": "slack",
        "label": "Slack #infra, 14 Mar",
        "timestamp": "2023-03-14T10:00:00Z",
        "author": "Engineer_A",
        "channelOrRepo": "#infra",
        "excerpt": "Our AWS bill doubled in March.",
        "url": "https://mock-slack.local/archives/C01/p1",
    }
    assert ask_over_http(FakeGraph(messages=[]))["sources"][0]["citation"] is None


# --- Live Neo4j ---------------------------------------------------------------

@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running to read the cited messages.",
)
def test_live_every_loaded_message_can_be_cited() -> None:
    from rag import ingest
    from rag.config import RagSettings
    from rag.graph_client import Neo4jReader
    from rag.messages import load_messages

    settings = RagSettings.from_env()
    records, _, _ = ingest.extract_records(ingest.read_messages(), use_llm=False)
    ingest.load_records(records, settings)
    reader = Neo4jReader(settings)
    try:
        found = load_messages(reader, [r.message.id for r in records])
    finally:
        reader.close()

    assert set(found) == {r.message.id for r in records}
    for record in records:
        message = found[record.message.id]
        assert (message.text, message.url) == (record.message.text, record.message.url)
        assert message.timestamp == record.message.timestamp
        assert message.author.lower() == record.message.author
    assert {m.source for m in found.values()} == {"slack", "github", "jira"}
    assert all("PR #" in m.label for m in found.values() if m.source == "github")
