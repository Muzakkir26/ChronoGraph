"""Week 3 tests for the RAG engine: Cypher repair, keyword fallback and citation highlighting.

A fake chat model answers in order and a fake graph returns canned rows,
so no Neo4j or LLM is needed.
"""

from __future__ import annotations

import os

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from rag.api import build_router
from rag.chain import NO_FACTS_ANSWER, ChatSession, TemporalQAChain
from rag.citations import (
    clean_answer,
    cited_sources,
    highlight_spans,
    segment_answer,
)
from rag.cypher_guard import UnsafeCypherError, validate_cypher, CypherValidationError
from rag.fallback import FALLBACK_RELATIONS, fallback_cypher, search_terms
from rag.graph_client import QueryError, is_statement_error
from rag.sessions import SessionStore
from rag.timeline import build_timeline

GOOD_QUERY = (
    "MATCH (p:Person)-[r:ARGUED_AGAINST]->(t:Technology {id: 'aws'}) "
    "OPTIONAL MATCH (m:Message {id: r.source_id}) "
    "RETURN p.name AS fact, r.timestamp AS timestamp, r.source_id AS source_id, m.text AS text "
    "ORDER BY timestamp LIMIT 10"
)
BAD_LABEL_QUERY = "MATCH (e:Employee)-[r:ARGUED_AGAINST]->(t:Technology) RETURN e LIMIT 5"
ROWS = [
    {"fact": "Engineer_A argued against AWS", "timestamp": "2023-03-14T10:00:00Z",
     "source_id": "slack-1042", "text": "Our AWS bill doubled after the migration to EKS."},
    {"fact": "Engineer_B advocated for GCP", "timestamp": "2023-05-02T09:00:00Z",
     "source_id": "jira-ops-12", "text": "GCP committed-use discounts cut compute cost by 30%."},
]
ANSWER = (
    "In March 2023 Engineer_A said the AWS bill doubled [slack-1042]. "
    "In May Engineer_B pushed for GCP discounts [jira-ops-12] [made-up-99]."
)


class FakeGraph:
    """Returns `results` in order (rows, or an exception to raise); then the last one."""

    def __init__(self, *results):
        self.results = list(results)
        self.queries: list[str] = []

    def run(self, query):
        self.queries.append(query)
        result = self.results.pop(0) if len(self.results) > 1 else self.results[0]
        if isinstance(result, Exception):
            raise result
        return result


def chain_for(responses, graph, **kwargs) -> TemporalQAChain:
    return TemporalQAChain(FakeListChatModel(responses=responses), graph, **kwargs)


# --- guard: unsafe vs. schema mistakes ---------------------------------------------

def test_unsafe_queries_raise_the_unsafe_subclass() -> None:
    with pytest.raises(UnsafeCypherError):
        validate_cypher("MATCH (n) DETACH DELETE n")
    with pytest.raises(UnsafeCypherError):
        validate_cypher("MATCH (n) RETURN n; MATCH (m) RETURN m")
    with pytest.raises(CypherValidationError) as info:
        validate_cypher(BAD_LABEL_QUERY)
    assert not isinstance(info.value, UnsafeCypherError)


def test_statement_errors_are_told_apart_from_auth_errors() -> None:
    class Err(Exception):
        def __init__(self, code):
            self.code = code

    assert is_statement_error(Err("Neo.ClientError.Statement.SyntaxError"))
    assert not is_statement_error(Err("Neo.ClientError.Security.Unauthorized"))
    assert not is_statement_error(ValueError("no code"))


# --- repair ------------------------------------------------------------------------

def test_rejected_schema_query_is_repaired_once() -> None:
    graph = FakeGraph(ROWS)
    result = chain_for([BAD_LABEL_QUERY, GOOD_QUERY, ANSWER], graph).ask("Who argued against AWS?")

    assert graph.queries == [GOOD_QUERY]
    assert result.retrieval == "repaired"
    assert result.error is None
    assert [a.strategy for a in result.attempts] == ["generated", "repaired"]
    assert "Unknown node label: Employee" in result.attempts[0].error


def test_query_refused_by_neo4j_is_repaired() -> None:
    graph = FakeGraph(QueryError("Invalid input 'RETRUN'"), ROWS)
    result = chain_for([GOOD_QUERY, GOOD_QUERY, ANSWER], graph).ask("Who argued against AWS?")

    assert len(graph.queries) == 2
    assert result.retrieval == "repaired"
    assert result.attempts[0].error.startswith("Query failed")
    assert result.citations == ["slack-1042", "jira-ops-12"]


def test_repair_prompt_gets_the_failed_query_and_error() -> None:
    chain = chain_for([BAD_LABEL_QUERY, GOOD_QUERY, ANSWER], FakeGraph(ROWS))
    seen = {}
    original = chain._repair

    def spy(question, query, error):
        seen.update(question=question, query=query, error=error)
        return original(question, query, error)

    chain._repair = spy
    chain.ask("Who argued against AWS?")
    assert seen == {
        "question": "Who argued against AWS?",
        "query": BAD_LABEL_QUERY,
        "error": "Rejected query: Unknown node label: Employee",
    }


def test_unsafe_query_is_never_repaired_or_replaced() -> None:
    graph = FakeGraph(ROWS)
    result = chain_for(["MATCH (n) DETACH DELETE n", GOOD_QUERY], graph).ask("Delete AWS history")

    assert graph.queries == []
    assert result.answer == NO_FACTS_ANSWER
    assert result.error.startswith("Rejected query")
    assert [a.strategy for a in result.attempts] == ["generated"]


def test_gives_up_after_max_repairs_and_reports_last_error() -> None:
    graph = FakeGraph([])
    result = chain_for([BAD_LABEL_QUERY], graph, max_repairs=2, use_fallback=False).ask("Who?")

    assert graph.queries == []
    assert [a.strategy for a in result.attempts] == ["generated", "repaired", "repaired"]
    assert result.error == "Rejected query: Unknown node label: Employee"
    assert result.cypher is None


def test_negative_max_repairs_is_refused() -> None:
    with pytest.raises(ValueError):
        chain_for([GOOD_QUERY], FakeGraph([]), max_repairs=-1)


# --- fallback ----------------------------------------------------------------------

def test_search_terms_keep_entities_and_drop_question_words() -> None:
    assert search_terms("Why did we move from AWS to GCP in 2023, and what were the main concerns?") == [
        "aws", "gcp",
    ]
    assert search_terms("Who advocated for Postgres and k8s?") == ["postgresql", "kubernetes"]


def test_fallback_query_is_safe_and_filters_by_year() -> None:
    query = fallback_cypher("Why did we leave AWS in 2023?", max_rows=20)
    assert validate_cypher(query, max_rows=20) == query
    assert "['aws']" in query in query
    assert (
        "(r.timestamp >= datetime('2023-01-01T00:00:00Z') AND r.timestamp < datetime('2024-01-01T00:00:00Z'))"
        in query
    )
    assert all(rel in query for rel in FALLBACK_RELATIONS)
    assert query.endswith("LIMIT 20")


def test_fallback_gives_every_message_a_row_before_a_second_one() -> None:
    query = fallback_cypher("Why did we move from AWS to GCP?", max_rows=20)
    assert "WITH r.source_id AS source_id" in query and "AS rank" in query
    assert query.splitlines()[-1].startswith("ORDER BY rank,")


def test_fallback_terms_cannot_break_out_of_string_literals() -> None:
    query = fallback_cypher("aws') DETACH DELETE n //", max_rows=5)
    assert query is not None
    validate_cypher(query, max_rows=5)  # would raise if the quote got through
    assert "'aws'" in query and "')" not in query.split("WHERE", 1)[1].split("]", 1)[0]


def test_fallback_is_skipped_when_question_names_nothing() -> None:
    assert fallback_cypher("Why did they do that?") is None


def test_empty_result_falls_back_to_keyword_query() -> None:
    graph = FakeGraph([], ROWS)
    result = chain_for([GOOD_QUERY, ANSWER], graph).ask("Who argued against AWS in 2023?")

    assert len(graph.queries) == 2 and graph.queries[0] == GOOD_QUERY
    assert result.retrieval == "fallback"
    assert result.cypher == graph.queries[1]
    assert [(a.strategy, a.rows) for a in result.attempts] == [("generated", 0), ("fallback", 2)]
    assert result.error is None


def test_fallback_after_failed_repairs_clears_the_error() -> None:
    graph = FakeGraph(ROWS)
    result = chain_for([BAD_LABEL_QUERY, BAD_LABEL_QUERY, ANSWER], graph).ask("What about AWS?")

    assert result.retrieval == "fallback"
    assert result.error is None
    assert [a.strategy for a in result.attempts] == ["generated", "repaired", "fallback"]


def test_nothing_found_anywhere_keeps_no_facts_answer() -> None:
    graph = FakeGraph([])
    result = chain_for([GOOD_QUERY], graph).ask("Who argued against AWS?")
    assert result.answer == NO_FACTS_ANSWER
    assert result.cypher == GOOD_QUERY
    assert len(graph.queries) == 2


def test_fallback_can_be_turned_off() -> None:
    graph = FakeGraph([])
    chain_for([GOOD_QUERY], graph, use_fallback=False).ask("Who argued against AWS?")
    assert graph.queries == [GOOD_QUERY]


def test_session_remembers_turn_answered_by_fallback() -> None:
    graph = FakeGraph([], ROWS)
    session = ChatSession(chain_for([GOOD_QUERY, ANSWER], graph))
    session.ask("Who argued against AWS?")
    assert len(session.memory) == 1


# --- citation highlighting ---------------------------------------------------------

def test_made_up_citations_are_removed_from_the_answer() -> None:
    facts = build_timeline(ROWS)
    cleaned = clean_answer(ANSWER, facts)
    assert "[made-up-99]" not in cleaned
    assert cleaned.endswith("discounts [jira-ops-12].")
    # Brackets that are not source-like ids are left alone.
    assert clean_answer("Tagged [MOCK] and [draft].", facts) == "Tagged [MOCK] and [draft]."


def test_answer_is_split_into_numbered_segments() -> None:
    segments = segment_answer("A [s-1]. B [s-2] and A again [s-1].", ["s-1", "s-2"])
    assert [(s.text, s.number) for s in segments] == [
        ("A ", None), ("[s-1]", 1), (". B ", None), ("[s-2]", 2),
        (" and A again ", None), ("[s-1]", 1), (".", None),
    ]
    assert "".join(s.text for s in segments) == "A [s-1]. B [s-2] and A again [s-1]."


def test_highlight_spans_match_whole_words_and_merge_neighbours() -> None:
    text = "Our AWS bill doubled after the migration."
    spans = highlight_spans(text, {"aws", "bill", "doubled", "migr"})
    assert [text[h.start:h.end] for h in spans] == ["AWS bill doubled"]
    assert highlight_spans(text, set()) == []
    assert highlight_spans("", {"aws"}) == []


def test_cited_sources_carry_text_facts_and_highlights() -> None:
    facts = build_timeline(ROWS)
    answer = clean_answer(ANSWER, facts)
    sources = cited_sources(answer, facts, ["slack-1042", "jira-ops-12"])

    first, second = sources
    assert (first.number, first.source_id, first.date) == (1, "slack-1042", "2023-03-14")
    assert first.facts == ["Engineer_A argued against AWS"]
    assert [first.text[h.start:h.end] for h in first.highlights] == ["AWS bill doubled"]
    assert second.number == 2
    assert [second.text[h.start:h.end] for h in second.highlights] == ["GCP", "discounts"]


def test_api_returns_segments_sources_and_retrieval() -> None:
    graph = FakeGraph(ROWS)
    chain = chain_for([GOOD_QUERY, ANSWER], graph)
    app = FastAPI()
    app.include_router(build_router(SessionStore(lambda: ChatSession(chain))))
    body = TestClient(app).post("/ask", json={"question": "Who argued against AWS?"}).json()

    assert "[made-up-99]" not in body["answer"]
    assert body["retrieval"] == "generated"
    assert body["attempts"] == [
        {"strategy": "generated", "cypher": GOOD_QUERY, "rows": 2, "error": None}
    ]
    assert [s["number"] for s in body["answer_segments"] if s["source_id"]] == [1, 2]
    assert "".join(s["text"] for s in body["answer_segments"]) == body["answer"]
    assert [t["citation_number"] for t in body["timeline"]] == [1, 2]
    source = body["sources"][0]
    assert source["source_id"] == "slack-1042"
    assert source["text"][source["highlights"][0]["start"]:source["highlights"][0]["end"]] == "AWS bill doubled"


# --- live (Neo4j with mock data) -----------------------------------------------------

@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running to test queries on loaded mock data.",
)
def test_live_fallback_finds_memcached_history_and_bad_cypher_is_a_query_error() -> None:
    from graph import data_loader
    from rag.config import RagSettings
    from rag.graph_client import Neo4jReader

    data_loader.main()  # MERGE-based, safe to repeat
    reader = Neo4jReader(RagSettings.from_env())
    try:
        query = validate_cypher(fallback_cypher("Why did we replace Memcached in 2025?"))
        facts = build_timeline(reader.run(query))
        with pytest.raises(QueryError):
            reader.run("MATCH (n) RETRUN n")
    finally:
        reader.close()

    assert facts and all(f.timestamp and f.timestamp.year == 2025 for f in facts)
    assert any("Memcached (replaced)" in f.fact for f in facts)
    assert all(f.source_id for f in facts)
