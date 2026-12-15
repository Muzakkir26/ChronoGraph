"""Week 1 tests for the RAG engine: Cypher guard, timeline ordering and the QA chain.

They use a fake chat model and a fake graph, so no Neo4j or LLM is needed.
"""

from __future__ import annotations

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from rag.chain import NO_FACTS_ANSWER, TemporalQAChain, extract_citations
from rag.cypher_guard import CypherValidationError, validate_cypher
from rag.schema import schema_text
from rag.timeline import build_timeline, format_timeline

GOOD_QUERY = (
    "MATCH (p:Person)-[r:ARGUED_AGAINST]->(t:Technology {id: 'aws'}) "
    "RETURN p.name AS fact, r.timestamp AS timestamp, r.source_id AS source_id "
    "ORDER BY timestamp LIMIT 10"
)


class FakeGraph:
    def __init__(self, rows):
        self.rows = rows
        self.queries: list[str] = []

    def run(self, query):
        self.queries.append(query)
        return self.rows


# --- Cypher guard -------------------------------------------------------------

def test_valid_query_passes_unchanged() -> None:
    assert validate_cypher(GOOD_QUERY) == GOOD_QUERY


def test_strips_code_fences_and_semicolon() -> None:
    assert validate_cypher(f"```cypher\n{GOOD_QUERY};\n```") == GOOD_QUERY


@pytest.mark.parametrize(
    "query",
    [
        "MATCH (n) DETACH DELETE n",
        "CREATE (p:Person {id: 'x'}) RETURN p",
        "MATCH (p:Person) SET p.name = 'x' RETURN p",
        "MERGE (t:Technology {id: 'aws'}) RETURN t",
        "CALL db.labels()",
        "LOAD CSV FROM 'file:///x.csv' AS row RETURN row",
        "MATCH (n) RETURN n; MATCH (m) DELETE m",
    ],
)
def test_rejects_write_and_multi_statement_queries(query: str) -> None:
    with pytest.raises(CypherValidationError):
        validate_cypher(query)


def test_keywords_inside_strings_are_allowed() -> None:
    query = "MATCH (m:Message) WHERE m.text CONTAINS 'delete the old cluster' RETURN m.text LIMIT 5"
    assert validate_cypher(query) == query


def test_rejects_unknown_label_and_relation() -> None:
    with pytest.raises(CypherValidationError, match="label"):
        validate_cypher("MATCH (e:Employee) RETURN e LIMIT 5")
    with pytest.raises(CypherValidationError, match="relationship"):
        validate_cypher("MATCH (p:Person)-[:LIKES]->(t:Technology) RETURN p LIMIT 5")


def test_adds_and_caps_limit() -> None:
    assert validate_cypher("MATCH (t:Technology) RETURN t", max_rows=20).endswith("LIMIT 20")
    assert validate_cypher("MATCH (t:Technology) RETURN t LIMIT 999", max_rows=20).endswith("LIMIT 20")


def test_schema_text_lists_contract_relations() -> None:
    text = schema_text()
    for rel in ("ADVOCATED_FOR", "ARGUED_AGAINST", "AFFECTS", "SUPERSEDES"):
        assert rel in text


# --- Timeline -----------------------------------------------------------------

def test_timeline_sorts_by_date_dedupes_and_puts_undated_last() -> None:
    rows = [
        {"fact": "Moved to GCP", "timestamp": "2023-06-01T09:00:00Z", "source_id": "jira-ops-12"},
        {"fact": "No date", "timestamp": None, "source_id": "slack-x"},
        {"fact": "Cost concerns on AWS", "timestamp": "2023-03-14T10:00:00+02:00", "source_id": "slack-1042"},
        {"fact": "Moved to GCP", "timestamp": "2023-06-01T09:00:00Z", "source_id": "jira-ops-12"},
    ]
    facts = build_timeline(rows)
    assert [f.fact for f in facts] == ["Cost concerns on AWS", "Moved to GCP", "No date"]
    assert facts[0].date == "2023-03-14"
    assert "2023-03-14: Cost concerns on AWS [slack-1042]" in format_timeline(facts)


# --- Chain --------------------------------------------------------------------

def test_chain_answers_with_cited_sources_in_date_order() -> None:
    rows = [
        {"fact": "Team moved to GCP", "timestamp": "2023-06-01T09:00:00Z", "source_id": "jira-ops-12"},
        {"fact": "Engineer_A argued against AWS cost", "timestamp": "2023-03-14T10:00:00Z", "source_id": "slack-1042"},
    ]
    llm = FakeListChatModel(
        responses=[
            GOOD_QUERY,
            "In March 2023 cost worries came up [slack-1042]. In June the team moved [jira-ops-12] [made-up-1].",
        ]
    )
    graph = FakeGraph(rows)
    result = TemporalQAChain(llm, graph).ask("Why did we move from AWS to GCP?")

    assert graph.queries == [GOOD_QUERY]
    assert [f.source_id for f in result.timeline] == ["slack-1042", "jira-ops-12"]
    assert result.citations == ["slack-1042", "jira-ops-12"]  # made-up id dropped
    assert result.error is None


def test_chain_refuses_unsafe_cypher_without_touching_graph() -> None:
    llm = FakeListChatModel(responses=["MATCH (n) DETACH DELETE n"])
    graph = FakeGraph([])
    result = TemporalQAChain(llm, graph).ask("Delete everything")

    assert graph.queries == []
    assert result.cypher is None
    assert result.answer == NO_FACTS_ANSWER
    assert "Rejected" in result.error


def test_chain_says_so_when_graph_is_empty() -> None:
    llm = FakeListChatModel(responses=[GOOD_QUERY])
    result = TemporalQAChain(llm, FakeGraph([])).ask("Who argued against AWS?")
    assert result.answer == NO_FACTS_ANSWER
    assert result.citations == []


def test_extract_citations_ignores_unknown_ids() -> None:
    facts = build_timeline([{"fact": "x", "timestamp": "2024-01-01T00:00:00Z", "source_id": "gh-pr-7"}])
    assert extract_citations("See [gh-pr-7] and [nope] and [gh-pr-7].", facts) == ["gh-pr-7"]
