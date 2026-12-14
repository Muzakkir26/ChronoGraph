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


def test_technology_alias_normalization() -> None:
    assert normalize_id("Postgres", label="Technology") == "postgresql"
    assert normalize_id("PostgreSQL", label="Technology") == "postgresql"
    assert normalize_id("Next.js", label="Technology") == "next-js"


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
