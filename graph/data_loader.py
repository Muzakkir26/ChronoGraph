
"""Validated, repeatable mock-data loader for ChronoGraph."""

from __future__ import annotations

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

from graph.models import (
    ALLOWED_LABELS,
    ALLOWED_RELATIONS,
    ExtractionRecord,
)

ROOT = Path(__file__).resolve().parents[1]

DATA_FILES = (
    ROOT / "data" / "mock" / "sample_records.json",
    ROOT / "data" / "mock" / "relationship_coverage_records.json",
)


def load_records() -> list[ExtractionRecord]:
    """Read and validate every mock record before database writes."""
    records: list[ExtractionRecord] = []

    for file_path in DATA_FILES:
        if not file_path.is_file():
            raise FileNotFoundError(f"Dataset not found: {file_path}")

        with file_path.open(encoding="utf-8") as file:
            raw_records = json.load(file)

        if not isinstance(raw_records, list):
            raise ValueError(f"Expected a JSON array in {file_path.name}")

        for raw_record in raw_records:
            records.append(ExtractionRecord.model_validate(raw_record))

    return records


def merge_node(tx, label: str, properties: dict) -> None:
    """Merge one node using its validated label and unique ID."""
    if label not in ALLOWED_LABELS:
        raise ValueError(f"Unsupported node label: {label}")

    node_id = properties["id"]
    query = f"""
    MERGE (n:{label} {{id: $node_id}})
    SET n += $properties
    """
    tx.run(
        query,
        node_id=node_id,
        properties=properties,
    ).consume()


def write_record(tx, record: ExtractionRecord) -> None:
    """Write one validated message and all its extracted triples."""
    message = record.message

    message_properties = {
        "id": message.id,
        "source": message.source,
        "channel_or_repo": message.channel_or_repo,
        "author": message.author,
        "timestamp": message.timestamp,
        "text": message.text,
    }

    if message.url is not None:
        message_properties["url"] = message.url

    merge_node(tx, "Message", message_properties)

    for triple in record.triples:
        if triple.relation not in ALLOWED_RELATIONS:
            raise ValueError(f"Unsupported relationship: {triple.relation}")

        for entity in (triple.subject, triple.object):
            properties = entity.model_dump(exclude_none=True)
            label = properties.pop("label")
            merge_node(tx, label, properties)

        query = f"""
        MATCH (s:{triple.subject.label} {{id: $subject_id}})
        MATCH (o:{triple.object.label} {{id: $object_id}})
        MERGE (s)-[r:{triple.relation} {{
            source_id: $source_id,
            timestamp: $timestamp
        }}]->(o)
        SET r.action = $action
        """

        tx.run(
            query,
            subject_id=triple.subject.id,
            object_id=triple.object.id,
            source_id=triple.source_id,
            timestamp=triple.timestamp,
            action=triple.action,
        ).consume()


def main() -> None:
    """Validate all input records, then load them into Neo4j."""
    load_dotenv(ROOT / ".env")

    records = load_records()

    total_triples = sum(len(record.triples) for record in records)

    print("DATA VALIDATION PASSED")
    print(f"Messages: {len(records)}")
    print(f"Triples: {total_triples}")

    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "password")

    with GraphDatabase.driver(uri, auth=(user, password)) as driver:
        driver.verify_connectivity()

        with driver.session() as session:
            for record in records:
                session.execute_write(write_record, record)

            node_count = session.run(
                "MATCH (n) RETURN count(n) AS total"
            ).single()["total"]

            relationship_count = session.run(
                "MATCH ()-[r]->() RETURN count(r) AS total"
            ).single()["total"]

    print("NEO4J DATA LOADING COMPLETED")
    print("Total nodes:", node_count)
    print("Total relationships:", relationship_count)


if __name__ == "__main__":
    main()