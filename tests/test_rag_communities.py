"""Tests for community summarization and overview answers.

A fake chat model answers in order and a fake graph returns canned edge rows,
so no Neo4j or LLM is needed.
"""

from __future__ import annotations

import os

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from rag.api import build_router
from rag.chain import ChatSession, TemporalQAChain
from rag.communities import (
    EDGES_QUERY,
    CommunityIndex,
    CommunitySummarizer,
    detect_communities,
    label_propagation,
    edges_from_rows,
    load_edges,
    looks_like_overview,
)
from rag.cypher_guard import validate_cypher
from rag.sessions import SessionStore


def edge(start, start_label, relation, end, end_label, ts, source, text=None, action=None):
    return {
        "start_id": start.lower(), "start_label": start_label, "start_name": start,
        "relation": relation, "action": action,
        "end_id": end.lower(), "end_label": end_label, "end_name": end,
        "timestamp": ts, "source_id": source, "text": text,
    }


# Two separate topics: a cloud move (AWS -> GCP) and a cache change (Memcached -> Redis).
ROWS = [
    edge("Engineer_A", "Person", "ARGUED_AGAINST", "AWS", "Technology", "2023-03-14T10:00:00Z",
         "slack-1042", "Our AWS bill doubled after the migration to EKS."),
    edge("Engineer_B", "Person", "ADVOCATED_FOR", "GCP", "Technology", "2023-05-02T09:00:00Z",
         "jira-ops-12", "GCP committed-use discounts cut compute cost by 30%."),
    edge("Engineer_A", "Person", "ADVOCATED_FOR", "GCP", "Technology", "2023-04-01T09:00:00Z",
         "slack-1100", "GCP pricing looks better for us."),
    edge("Engineer_B", "Person", "ARGUED_AGAINST", "AWS", "Technology", "2023-04-20T09:00:00Z",
         "slack-1150"),
    edge("Engineer_C", "Person", "ARGUED_AGAINST", "Memcached", "Technology", "2025-01-10T09:00:00Z",
         "gh-pr-7", "Memcached evictions keep dropping sessions."),
    edge("Engineer_C", "Person", "ADVOCATED_FOR", "Redis", "Technology", "2025-01-12T09:00:00Z",
         "gh-pr-8", "Redis gives us persistence and pub/sub."),
    edge("Engineer_D", "Person", "ADVOCATED_FOR", "Redis", "Technology", "2025-02-01T09:00:00Z",
         "jira-cache-3"),
]

CLOUD_SUMMARY = (
    "In 2023 Engineer_A and Engineer_B argued against AWS over cost [slack-1042] "
    "and pushed for GCP discounts [jira-ops-12] [made-up-77]."
)
CACHE_SUMMARY = "In 2025 Engineer_C replaced Memcached with Redis [gh-pr-7] [gh-pr-8]."


class FakeGraph:
    def __init__(self, rows):
        self.rows = rows
        self.queries: list[str] = []

    def run(self, query):
        self.queries.append(query)
        return self.rows


def build_index(*answers) -> CommunityIndex:
    return CommunityIndex.build(FakeGraph(ROWS), FakeListChatModel(responses=list(answers)))


# --- detection ---------------------------------------------------------------------

def test_edges_query_passes_the_guard_unchanged() -> None:
    assert validate_cypher(EDGES_QUERY, max_rows=2000) == EDGES_QUERY
    graph = FakeGraph(ROWS)
    assert load_edges(graph) == ROWS and graph.queries == [EDGES_QUERY]


def test_rows_become_dated_facts_with_action() -> None:
    rows = [edge("Move off Memcached", "Decision", "AFFECTS", "Memcached", "Technology",
                 "2025-01-15T00:00:00Z", "gh-pr-9", action="replaced")]
    edges, nodes = edges_from_rows(rows + [{"start_id": None, "end_id": "x"}])
    assert len(edges) == 1
    assert edges[0].fact.fact == "Move off Memcached affects Memcached (replaced)"
    assert edges[0].fact.date == "2025-01-15"
    assert nodes["Technology:memcached"] == ("Technology", "Memcached")


def test_separate_topics_become_separate_communities() -> None:
    communities = detect_communities(ROWS)
    assert [c.id for c in communities] == ["community-1", "community-2"]

    cloud, cache = communities
    assert {m.name for m in cloud.members} == {"Engineer_A", "Engineer_B", "AWS", "GCP"}
    assert {m.name for m in cache.members} == {"Engineer_C", "Engineer_D", "Memcached", "Redis"}
    assert (cloud.start_date, cloud.end_date) == ("2023-03-14", "2023-05-02")
    assert [f.date for f in cloud.facts] == sorted(f.date for f in cloud.facts)
    assert cloud.source_ids == ["slack-1042", "slack-1100", "slack-1150", "jira-ops-12"]


def test_detection_is_deterministic_and_input_order_free() -> None:
    first = detect_communities(ROWS)
    again = detect_communities(list(reversed(ROWS)))
    assert [[m.key for m in c.members] for c in first] == [[m.key for m in c.members] for c in again]


def test_members_are_ranked_by_degree_and_title_skips_decisions() -> None:
    rows = ROWS[4:] + [
        edge("Use Redis", "Decision", "AFFECTS", "Redis", "Technology", "2025-01-20T00:00:00Z",
             "gh-pr-10", action="adopted"),
    ]
    (cache,) = detect_communities(rows)
    assert cache.members[0].name == "Redis" and cache.members[0].degree == 3
    assert "Use Redis" not in cache.title
    assert cache.title.startswith("Redis")


def test_small_communities_are_dropped() -> None:
    rows = ROWS + [edge("Engineer_E", "Person", "ADVOCATED_FOR", "Kafka", "Technology",
                        "2024-06-01T00:00:00Z", "slack-2000")]
    assert len(detect_communities(rows)) == 2
    assert len(detect_communities(rows, min_facts=1)) == 3


def test_label_propagation_ignores_self_loops() -> None:
    edges, _ = edges_from_rows([edge("X", "Decision", "SUPERSEDES", "X", "Decision",
                                     "2024-01-01T00:00:00Z", "s-1")])
    assert label_propagation(edges) == {}


def test_overview_questions_are_recognised() -> None:
    assert looks_like_overview("Give me an overview of our infrastructure")
    assert looks_like_overview("Summarize the history of the cache layer")
    assert looks_like_overview("What were the key decisions in 2023?")
    assert not looks_like_overview("Who argued against AWS?")


# --- summaries ---------------------------------------------------------------------

def test_summaries_drop_made_up_citations() -> None:
    index = build_index(CLOUD_SUMMARY, CACHE_SUMMARY)
    cloud = index.get("community-1")
    assert "[made-up-77]" not in cloud.summary
    assert cloud.citations == ["slack-1042", "jira-ops-12"]
    assert index.get("community-2").citations == ["gh-pr-7", "gh-pr-8"]
    assert index.get("community-9") is None


def test_summarizer_prompt_gets_members_period_and_timeline() -> None:
    llm = FakeListChatModel(responses=[CACHE_SUMMARY])
    summarizer = CommunitySummarizer(llm)
    seen = {}
    original = summarizer._chain.invoke

    class Spy:
        def invoke(self, values):
            seen.update(values)
            return original(values)

    summarizer._chain = Spy()
    summarizer.summarize(detect_communities(ROWS)[1])
    assert "Redis (Technology)" in seen["members"]
    assert seen["period"] == "2025-01-10 to 2025-02-01"
    assert "[gh-pr-7]" in seen["timeline"]


def test_relevant_prefers_named_members_then_largest() -> None:
    index = build_index(CLOUD_SUMMARY, CACHE_SUMMARY)
    assert [s.id for s in index.relevant("Summarize what happened with Redis")] == ["community-2"]
    assert [s.id for s in index.relevant("Give me an overview")] == ["community-1", "community-2"]
    assert [s.id for s in index.relevant("Give me an overview", limit=1)] == ["community-1"]


# --- chain -------------------------------------------------------------------------

def test_overview_question_is_answered_from_communities() -> None:
    index = build_index(CLOUD_SUMMARY, CACHE_SUMMARY)
    graph = FakeGraph([])
    answer = "We left AWS over cost [slack-1042] and moved caching to Redis [gh-pr-8] [fake-1-2]."
    chain = TemporalQAChain(FakeListChatModel(responses=[answer]), graph, communities=index)
    result = chain.ask("Give me an overview of the main changes")

    assert graph.queries == []  # no Cypher was generated
    assert result.retrieval == "communities"
    assert result.citations == ["slack-1042", "gh-pr-8"]
    assert "[fake-1-2]" not in result.answer
    assert [f.source_id for f in result.timeline] == ["slack-1042", "gh-pr-8"]
    assert [s.number for s in result.sources] == [1, 2]
    assert result.attempts[0].strategy == "communities"


def test_overview_without_index_uses_normal_retrieval() -> None:
    graph = FakeGraph([])
    chain = TemporalQAChain(FakeListChatModel(responses=["MATCH (n:Person) RETURN n LIMIT 5"]), graph)
    result = chain.ask("Give me an overview of AWS")
    assert result.retrieval is None and len(graph.queries) >= 1


def test_specific_question_ignores_communities() -> None:
    index = build_index(CLOUD_SUMMARY, CACHE_SUMMARY)
    graph = FakeGraph([])
    chain = TemporalQAChain(
        FakeListChatModel(responses=["MATCH (n:Person) RETURN n LIMIT 5"]), graph, communities=index
    )
    assert chain.ask("Who argued against AWS?").retrieval != "communities"
    assert graph.queries


# --- API ---------------------------------------------------------------------------

def client_for(index) -> TestClient:
    chain = TemporalQAChain(FakeListChatModel(responses=["unused"]), FakeGraph([]))
    app = FastAPI()
    app.include_router(build_router(SessionStore(lambda: ChatSession(chain)), index))
    return TestClient(app)


def test_api_lists_communities_and_returns_one_with_timeline() -> None:
    client = client_for(build_index(CLOUD_SUMMARY, CACHE_SUMMARY))
    listed = client.get("/communities").json()["communities"]
    assert [c["id"] for c in listed] == ["community-1", "community-2"]
    assert listed[1]["title"].split(", ")[0] == "Redis"
    assert listed[0]["fact_count"] == 4 and listed[0]["start_date"] == "2023-03-14"
    assert {"id": "aws", "label": "Technology", "name": "AWS", "degree": 2} in listed[0]["members"]

    detail = client.get("/communities/community-2").json()
    assert detail["citations"] == ["gh-pr-7", "gh-pr-8"]
    assert [t["citation_number"] for t in detail["timeline"]] == [1, 2, None]
    assert client.get("/communities/nope").status_code == 404


def test_api_communities_are_empty_without_index_and_503_when_build_fails() -> None:
    assert client_for(None).get("/communities").json() == {"communities": []}

    def broken() -> CommunityIndex:
        raise RuntimeError("no LLM configured")

    response = client_for(broken).get("/communities")
    assert response.status_code == 503
    assert "no LLM configured" in response.json()["detail"]


# --- live (Neo4j with mock data) -----------------------------------------------------

@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running to detect communities in the mock data.",
)
def test_live_mock_data_splits_into_dated_communities() -> None:
    from graph import data_loader
    from rag.config import RagSettings
    from rag.graph_client import Neo4jReader

    data_loader.main()  # MERGE-based, safe to repeat
    reader = Neo4jReader(RagSettings.from_env())
    try:
        communities = detect_communities(load_edges(reader))
    finally:
        reader.close()

    assert communities
    assert all(c.facts and all(f.source_id for f in c.facts) for c in communities)
    keys = [m.key for c in communities for m in c.members]
    assert len(keys) == len(set(keys))  # every node is in one community only
