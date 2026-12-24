
"""Week 2 Day 4 tests for Neo4j relationship endpoint integrity."""

import pytest

from graph.data_loader import write_record
from graph.models import ExtractionRecord
from tests.test_graph_week2 import FakeTransaction, make_record


RELATION_CASES = [
    ("AUTHORED", "Person", "Message", None),
    ("MADE", "Person", "Decision", None),
    ("AFFECTS", "Decision", "Technology", "adopted"),
    ("EVIDENCED_BY", "Decision", "Message", None),
    ("SUPERSEDES", "Decision", "Decision", None),
    ("MENTIONS", "Message", "Person", None),
    ("MENTIONS", "Message", "Technology", None),
    ("ADVOCATED_FOR", "Person", "Technology", None),
    ("ARGUED_AGAINST", "Person", "Technology", None),
]


def make_entity(label, entity_id):
    """Create an entity with the required properties for its label."""
    entity = {
        "label": label,
        "id": entity_id,
    }

    if label in ("Person", "Technology"):
        entity["name"] = entity_id.title()

    if label == "Decision":
        entity["summary"] = f"Decision summary for {entity_id}"

    return entity


def make_relationship_record(relation, subject_label, object_label, action):
    """Build a valid extraction record for a relationship test."""
    payload = make_record().model_dump()

    payload["triples"][0]["subject"] = make_entity(
        subject_label, "subject-test"
    )
    payload["triples"][0]["object"] = make_entity(
        object_label, "object-test"
    )
    payload["triples"][0]["relation"] = relation
    payload["triples"][0]["action"] = action

    return ExtractionRecord.model_validate(payload)


@pytest.mark.parametrize(
    "relation,subject_label,object_label,action",
    RELATION_CASES,
)
def test_relationship_query_uses_correct_endpoint_labels_and_ids(
    relation, subject_label, object_label, action
):
    tx = FakeTransaction()

    record = make_relationship_record(
        relation,
        subject_label,
        object_label,
        action,
    )

    write_record(tx, record)

    relationship_call = tx.calls[-1]
    query = relationship_call["query"]
    parameters = relationship_call["parameters"]

    assert f"MATCH (s:{subject_label} {{id: $subject_id}})" in query
    assert f"MATCH (o:{object_label} {{id: $object_id}})" in query
    assert f"MERGE (s)-[r:{relation}" in query

    assert parameters["subject_id"] == "subject-test"
    assert parameters["object_id"] == "object-test"
    assert parameters["source_id"] == record.message.id
    assert parameters["action"] == action
