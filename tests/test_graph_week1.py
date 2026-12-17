
"""Week 1 tests for ChronoGraph Neo4j schema, contract validation, and optional live DB."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from graph.models import ExtractionRecord, normalize_id
from graph.schema_init import apply_schema, load_cypher_statements

ROOT = Path(__file__).resolve().parents[1]


def test_example_contract_file_is_valid() -> None:
    contract_path = ROOT / "graph" / "contracts" / "triple_contract.json"
    data = json.loads(contract_path.read_text(encoding="utf-8"))
    for raw_record in data["example_records"]:
        record = ExtractionRecord.model_validate(raw_record)
        assert record.message.timestamp.utcoffset().total_seconds() == 0
        assert len(record.triples) == 3


def test_rejects_naive_timestamp_without_timezone() -> None:
    payload = {
        "message": {
            "id": "msg-1",
            "source": "slack",
            "channel_or_repo": "#eng",
            "author": "alice",
            "timestamp": "2025-02-14T10:30:00",
            "text": "Let's use Redis.",
        },
        "triples": [],
    }
    with pytest.raises(ValidationError, match="timezone"):
        ExtractionRecord.model_validate(payload)


def test_normalizes_timestamp_offset_to_utc() -> None:
    payload = {
        "message": {
            "id": "msg-offset",
            "source": "slack",
            "channel_or_repo": "#eng",
            "author": "alice",
            "timestamp": "2025-02-14T10:30:00+05:30",
            "text": "Let's use Redis.",
        },
        "triples": [],
    }

    record = ExtractionRecord.model_validate(payload)

    assert record.message.timestamp.isoformat() == "2025-02-14T05:00:00+00:00"


def test_rejects_unknown_relation_or_missing_action() -> None:
    bad_relation = {
        "message": {
            "id": "msg-2",
            "source": "github",
            "channel_or_repo": "org/api",
            "author": "bob",
            "timestamp": "2025-02-15T09:00:00Z",
            "text": "Chose PostgreSQL.",
        },
        "triples": [
            {
                "subject": {"label": "Person", "id": "bob", "name": "Bob"},
                "relation": "PICKED_TECH",
                "object": {"label": "Technology", "id": "postgres", "name": "PostgreSQL"},
                "timestamp": "2025-02-15T09:00:00Z",
                "source_id": "msg-2",
            }
        ],
    }
    with pytest.raises(ValidationError):
        ExtractionRecord.model_validate(bad_relation)

    missing_action = {
        "message": bad_relation["message"],
        "triples": [
            {
                "subject": {
                    "label": "Decision",
                    "id": "dec-pg",
                    "summary": "Use PostgreSQL",
                },
                "relation": "AFFECTS",
                "object": {"label": "Technology", "id": "postgres", "name": "PostgreSQL"},
                "timestamp": "2025-02-15T09:00:00Z",
                "source_id": "msg-2",
            }
        ],
    }
    with pytest.raises(ValidationError, match="action"):
        ExtractionRecord.model_validate(missing_action)


def test_rejects_mismatched_triple_source_id() -> None:
    contract_path = ROOT / "graph" / "contracts" / "triple_contract.json"
    data = json.loads(contract_path.read_text(encoding="utf-8"))

    record = data["example_records"][0]
    record["triples"][0]["source_id"] = "wrong-message-id"

    with pytest.raises(ValidationError, match="source_id"):
        ExtractionRecord.model_validate(record)


def test_technology_alias_normalization() -> None:
    assert normalize_id("Postgres", label="Technology") == "postgresql"
    assert normalize_id("PostgreSQL", label="Technology") == "postgresql"
    assert normalize_id("Next.js", label="Technology") == "next-js"


def test_rejects_invalid_relation_endpoint_labels() -> None:
    bad_endpoints = {
        "message": {
            "id": "msg-3",
            "source": "slack",
            "channel_or_repo": "#arch",
            "author": "alice",
            "timestamp": "2025-02-16T11:00:00Z",
            "text": "Redis cannot make decisions.",
        },
        "triples": [
            {
                "subject": {"label": "Technology", "id": "redis", "name": "Redis"},
                "relation": "MADE",
                "object": {"label": "Person", "id": "alice", "name": "Alice"},
                "timestamp": "2025-02-16T11:00:00Z",
                "source_id": "msg-3",
            }
        ],
    }
    with pytest.raises(ValidationError, match="requires subject"):
        ExtractionRecord.model_validate(bad_endpoints)


def test_schema_cypher_contains_expected_constraints_and_indexes() -> None:
    stmts = load_cypher_statements(ROOT / "graph" / "schema.cypher")
    assert len(stmts) == 7
    joined = "\n".join(stmts)
    for label in ("Person", "Technology", "Decision", "Message"):
        assert f":{label})" in joined
    assert "FULLTEXT INDEX entity_search" in joined


@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running to test live DB schema.",
)
def test_live_neo4j_schema_applies_cleanly() -> None:
    constraints, indexes = apply_schema()
    assert constraints >= 4
    assert indexes >= 3

def test_accepts_all_remaining_relationship_types() -> None:
    message = {
        "id": "msg-relationship-coverage",
        "source": "slack",
        "channel_or_repo": "#architecture",
        "author": "alice",
        "timestamp": "2025-02-17T10:00:00Z",
        "text": "[MOCK DATA] Relationship validation test.",
    }

    valid_triples = [
        {
            "subject": {
                "label": "Decision",
                "id": "dec-new",
                "summary": "Adopt the new architecture",
            },
            "relation": "SUPERSEDES",
            "object": {
                "label": "Decision",
                "id": "dec-old",
                "summary": "Use the previous architecture",
            },
        },
        {
            "subject": {
                "label": "Message",
                "id": "msg-relationship-coverage",
            },
            "relation": "MENTIONS",
            "object": {
                "label": "Person",
                "id": "bob",
                "name": "Bob",
            },
        },
        {
            "subject": {
                "label": "Message",
                "id": "msg-relationship-coverage",
            },
            "relation": "MENTIONS",
            "object": {
                "label": "Technology",
                "id": "redis",
                "name": "Redis",
            },
        },
        {
            "subject": {
                "label": "Person",
                "id": "alice",
                "name": "Alice",
            },
            "relation": "ADVOCATED_FOR",
            "object": {
                "label": "Technology",
                "id": "redis",
                "name": "Redis",
            },
        },
        {
            "subject": {
                "label": "Person",
                "id": "alice",
                "name": "Alice",
            },
            "relation": "ARGUED_AGAINST",
            "object": {
                "label": "Technology",
                "id": "memcached",
                "name": "Memcached",
            },
        },
    ]

    for triple in valid_triples:
        triple["timestamp"] = message["timestamp"]
        triple["source_id"] = message["id"]

        record = ExtractionRecord.model_validate({
            "message": message,
            "triples": [triple],
        })

        assert len(record.triples) == 1

def test_all_mock_datasets_cover_contract() -> None:
    from graph.models import ALLOWED_RELATIONS

    mock_dir = ROOT / "data" / "mock"
    dataset_files = [
        mock_dir / "sample_records.json",
        mock_dir / "relationship_coverage_records.json",
    ]

    all_records = []

    for dataset_file in dataset_files:
        raw_records = json.loads(dataset_file.read_text(encoding="utf-8"))
        all_records.extend(
            ExtractionRecord.model_validate(item)
            for item in raw_records
        )

    relationships = {
        triple.relation
        for record in all_records
        for triple in record.triples
    }

    sources = {
        record.message.source
        for record in all_records
    }

    assert len(all_records) == 5
    assert sum(len(record.triples) for record in all_records) == 10
    assert sources == {"slack", "github", "jira"}
    assert relationships == set(ALLOWED_RELATIONS)
