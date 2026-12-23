"""RAG engine vs. the graph the loader actually writes.

Checks that the prompt schema, the example queries and the timeline match
graph/models.py and graph/data_loader.py, using the mock records in data/mock.
The live test at the bottom needs Neo4j (RUN_NEO4J_TESTS=1).
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from graph.models import ALLOWED_RELATION_ENDPOINTS, ExtractionRecord, MessageRecord
from rag.chain import TemporalQAChain
from rag.cypher_guard import normalize_temporal_filters, validate_cypher
from rag.prompts import CYPHER_EXAMPLES
from rag.schema import NODE_PROPERTIES, RELATIONSHIP_PATTERNS, entity_property_names, schema_text
from rag.timeline import build_timeline

ROOT = Path(__file__).resolve().parents[1]
MOCK_FILES = (
    ROOT / "data" / "mock" / "sample_records.json",
    ROOT / "data" / "mock" / "relationship_coverage_records.json",
)


def mock_records() -> list[ExtractionRecord]:
    records: list[ExtractionRecord] = []
    for path in MOCK_FILES:
        records += [ExtractionRecord.model_validate(r) for r in json.loads(path.read_text("utf-8"))]
    return records


class Neo4jDateTimeStub:
    """Behaves like neo4j.time.DateTime, which the driver returns for DateTime values."""

    def __init__(self, value: datetime) -> None:
        self._value = value

    def to_native(self) -> datetime:
        return self._value


def affects_rows(records: list[ExtractionRecord], tech_id: str) -> list[dict]:
    """Rows shaped like the 'decisions affected <tech>' example query returns."""
    texts = {r.message.id: r.message.text for r in records}
    rows = []
    for record in records:
        for t in record.triples:
            if t.relation == "AFFECTS" and t.object.id == tech_id:
                rows.append(
                    {
                        "fact": f"{t.subject.summary} ({t.action} {t.object.name})",
                        "timestamp": Neo4jDateTimeStub(t.timestamp),
                        "source_id": t.source_id,
                        "text": texts.get(t.source_id),
                    }
                )
    return rows


class FakeGraph:
    def __init__(self, rows):
        self.rows = rows
        self.queries: list[str] = []

    def run(self, query):
        self.queries.append(query)
        return self.rows


# --- Schema matches the loader ------------------------------------------------

def test_node_properties_exist_in_the_contract() -> None:
    entity_props = entity_property_names()
    for label in ("Person", "Technology", "Decision"):
        assert set(NODE_PROPERTIES[label]) <= entity_props, label
    assert NODE_PROPERTIES["Message"] == list(MessageRecord.model_fields)


def test_decision_has_no_timestamp_property() -> None:
    # The loader never sets one; facts must use the relationship timestamp.
    assert "timestamp" not in NODE_PROPERTIES["Decision"]
    assert "Decision nodes have no timestamp" in schema_text()


def test_relationship_patterns_cover_every_contract_endpoint() -> None:
    expected = {
        (s, rel, e)
        for rel, (starts, ends) in ALLOWED_RELATION_ENDPOINTS.items()
        for s in starts
        for e in ends
    }
    assert set(RELATIONSHIP_PATTERNS) == expected


def test_schema_text_explains_datetime_filters() -> None:
    text = schema_text()
    assert "DateTime" in text
    assert "r.timestamp.year = 2023" in text


# --- Prompt examples ----------------------------------------------------------

@pytest.mark.parametrize("question,query", CYPHER_EXAMPLES)
def test_prompt_examples_pass_the_guard_unchanged(question: str, query: str) -> None:
    assert validate_cypher(query) == query


@pytest.mark.parametrize("question,query", CYPHER_EXAMPLES)
def test_prompt_examples_never_compare_timestamps_as_strings(question: str, query: str) -> None:
    assert not re.search(r"timestamp\s+STARTS\s+WITH", query, re.IGNORECASE)
    assert not re.search(r"timestamp\s*[<>=]+\s*'", query)


# --- Temporal filter rewrite --------------------------------------------------

@pytest.mark.parametrize(
    "before,after",
    [
        ("WHERE r.timestamp STARTS WITH '2023'", "WHERE r.timestamp.year = 2023"),
        (
            "WHERE m.timestamp STARTS WITH '2023-03'",
            "WHERE m.timestamp.year = 2023 AND m.timestamp.month = 3",
        ),
        ("WHERE r.timestamp >= '2023-01-01'", "WHERE r.timestamp >= datetime('2023-01-01')"),
        (
            "WHERE r.timestamp < '2024-01-01T00:00:00Z'",
            "WHERE r.timestamp < datetime('2024-01-01T00:00:00Z')",
        ),
        ("WHERE '2023-06-30' >= r.timestamp", "WHERE datetime('2023-06-30') >= r.timestamp"),
    ],
)
def test_string_timestamp_filters_become_datetime(before: str, after: str) -> None:
    assert normalize_temporal_filters(before) == after


def test_rewrite_leaves_correct_filters_and_other_strings_alone() -> None:
    query = (
        "MATCH (m:Message) WHERE m.timestamp.year = 2023 "
        "AND toString(m.timestamp) STARTS WITH '2023' AND m.channel_or_repo = '#infra' "
        "RETURN m.text LIMIT 5"
    )
    assert normalize_temporal_filters(query) == query


def test_guard_applies_the_rewrite() -> None:
    raw = (
        "MATCH (d:Decision)-[r:AFFECTS]->(t:Technology) WHERE r.timestamp STARTS WITH '2025' "
        "RETURN d.summary AS fact, r.timestamp AS timestamp, r.source_id AS source_id LIMIT 5"
    )
    assert "r.timestamp.year = 2025" in validate_cypher(raw)


# --- Mock data through the timeline and chain ---------------------------------

def test_mock_records_validate_against_the_contract() -> None:
    records = mock_records()
    assert records
    assert all(t.timestamp.tzinfo is not None for r in records for t in r.triples)


def test_timeline_reads_driver_datetimes_from_mock_data() -> None:
    facts = build_timeline(affects_rows(mock_records(), "memcached"))
    assert len(facts) == 1
    assert facts[0].timestamp == datetime(2025, 2, 14, 10, 30, tzinfo=timezone.utc)
    assert facts[0].source_id == "slack-arch-2025-02-14-001"
    assert "Memcached to Redis" in facts[0].text


def test_chain_cites_real_message_ids_from_mock_data() -> None:
    records = mock_records()
    message_ids = {r.message.id for r in records}
    query = dict(CYPHER_EXAMPLES)["What decisions affected Redis in 2025?"]
    llm = FakeListChatModel(
        responses=[
            query,
            "On 14 Feb 2025 the team adopted Redis for session caching "
            "[slack-arch-2025-02-14-001] [slack-made-up-999].",
        ]
    )
    graph = FakeGraph(affects_rows(records, "redis"))
    result = TemporalQAChain(llm, graph).ask("What decisions affected Redis in 2025?")

    assert graph.queries == [query]
    assert result.citations == ["slack-arch-2025-02-14-001"]
    assert set(result.citations) <= message_ids


# --- Live Neo4j ---------------------------------------------------------------

@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running to test queries on loaded mock data.",
)
def test_live_examples_return_dated_cited_rows() -> None:
    from graph import data_loader
    from rag.config import RagSettings
    from rag.graph_client import Neo4jReader

    data_loader.main()  # MERGE-based, safe to repeat
    reader = Neo4jReader(RagSettings.from_env())
    try:
        results = {q: build_timeline(reader.run(validate_cypher(cy))) for q, cy in CYPHER_EXAMPLES}
    finally:
        reader.close()

    redis = results["What decisions affected Redis in 2025?"]
    memcached = results["Why did we replace Memcached?"]
    # The 2023 history (rag/ingest.py) may be loaded too, so only the year filter pins the year.
    assert redis and memcached
    assert {fact.timestamp.year for fact in redis} == {2025}
    for facts in (redis, memcached):
        assert all(fact.timestamp is not None for fact in facts)
        assert "slack-arch-2025-02-14-001" in {fact.source_id for fact in facts}
