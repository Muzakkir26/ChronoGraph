
"""Week 2 tests for Neo4j loader integrity and repeatable writes."""

from __future__ import annotations

from graph.data_loader import merge_node, write_record
from graph.models import ExtractionRecord


class FakeResult:
    def consume(self):
        return None


class FakeTransaction:
    """Capture Cypher queries without connecting to a live Neo4j database."""

    def __init__(self):
        self.calls = []

    def run(self, query, **parameters):
        self.calls.append({
            "query": query,
            "parameters": parameters,
        })
        return FakeResult()


def make_record() -> ExtractionRecord:
    """Build one valid record for loader tests."""
    return ExtractionRecord.model_validate({
        "message": {
            "id": "week2-msg-001",
            "source": "slack",
            "channel_or_repo": "#architecture",
            "author": "alice",
            "timestamp": "2025-02-17T10:00:00Z",
            "text": "We decided to use Redis.",
        },
        "triples": [
            {
                "subject": {
                    "label": "Person",
                    "id": "alice",
                    "name": "Alice",
                },
                "relation": "MADE",
                "object": {
                    "label": "Decision",
                    "id": "decision-redis",
                    "summary": "Use Redis for caching.",
                    "status": "accepted",
                },
                "timestamp": "2025-02-17T10:00:00Z",
                "source_id": "week2-msg-001",
            }
        ],
    })


def test_merge_node_uses_merge_and_parameterized_id():
    tx = FakeTransaction()

    merge_node(
        tx,
        "Person",
        {"id": "alice", "name": "Alice"},
    )

    assert len(tx.calls) == 1
    assert "MERGE (n:Person {id: $node_id})" in tx.calls[0]["query"]
    assert tx.calls[0]["parameters"]["node_id"] == "alice"


def test_merge_node_rejects_unsupported_label():
    tx = FakeTransaction()

    try:
        merge_node(tx, "UnknownLabel", {"id": "test"})
        assert False, "Unsupported label should raise ValueError"
    except ValueError as error:
        assert "Unsupported node label" in str(error)

    assert tx.calls == []


def test_write_record_uses_merge_for_nodes_and_relationship():
    tx = FakeTransaction()
    record = make_record()

    write_record(tx, record)

    # Message + Person + Decision + one relationship.
    assert len(tx.calls) == 4

    node_queries = [call["query"] for call in tx.calls[:3]]
    relationship_query = tx.calls[3]["query"]

    assert all("MERGE (n:" in query for query in node_queries)
    assert "MERGE (s)-[r:MADE" in relationship_query

    relationship_parameters = tx.calls[3]["parameters"]
    assert relationship_parameters["subject_id"] == "alice"
    assert relationship_parameters["object_id"] == "decision-redis"
    assert relationship_parameters["source_id"] == "week2-msg-001"


def test_write_record_preserves_timestamp_and_action():
    tx = FakeTransaction()
    record = make_record()

    write_record(tx, record)

    relationship_parameters = tx.calls[3]["parameters"]

    assert relationship_parameters["timestamp"] == record.triples[0].timestamp
    assert relationship_parameters["action"] is None
