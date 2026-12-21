
"""Week 2 Day 2 tests for Neo4j data integrity."""

from tests.test_graph_week2 import FakeTransaction, make_record
from graph.data_loader import write_record


def test_message_properties_are_preserved():
    tx = FakeTransaction()
    record = make_record()

    write_record(tx, record)

    message_call = tx.calls[0]
    properties = message_call["parameters"]["properties"]

    assert properties["id"] == "week2-msg-001"
    assert properties["source"] == "slack"
    assert properties["channel_or_repo"] == "#architecture"
    assert properties["author"] == "alice"
    assert properties["text"] == "We decided to use Redis."
    assert properties["timestamp"] == record.message.timestamp


def test_entity_properties_are_preserved():
    tx = FakeTransaction()
    record = make_record()

    write_record(tx, record)

    person_call = tx.calls[1]
    decision_call = tx.calls[2]

    assert person_call["parameters"]["properties"]["name"] == "Alice"
    assert decision_call["parameters"]["properties"]["summary"] == (
        "Use Redis for caching."
    )
    assert decision_call["parameters"]["properties"]["status"] == "accepted"


def test_relationship_merge_key_contains_provenance():
    tx = FakeTransaction()
    record = make_record()

    write_record(tx, record)

    relationship_call = tx.calls[3]
    query = relationship_call["query"]
    parameters = relationship_call["parameters"]

    assert "source_id: $source_id" in query
    assert "timestamp: $timestamp" in query
    assert parameters["source_id"] == "week2-msg-001"
    assert parameters["timestamp"] == record.triples[0].timestamp


def test_relationship_action_is_set_explicitly():
    tx = FakeTransaction()
    record = make_record()

    write_record(tx, record)

    relationship_call = tx.calls[3]

    assert "SET r.action = $action" in relationship_call["query"]
    assert relationship_call["parameters"]["action"] is None
