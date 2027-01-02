import os
from pathlib import Path

import pytest
from dotenv import load_dotenv
from neo4j import GraphDatabase

from graph.schema_init import load_cypher_statements


ROOT = Path(__file__).resolve().parents[1]
AUDIT_FILE = ROOT / "graph" / "audits.cypher"


@pytest.fixture(scope="module")
def neo4j_session():
    load_dotenv(ROOT / ".env")

    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "password")

    with GraphDatabase.driver(uri, auth=(user, password)) as driver:
        driver.verify_connectivity()

        with driver.session() as session:
            yield session


def get_audit_queries():
    return load_cypher_statements(AUDIT_FILE)


@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running.",
)
def test_live_audit_1_required_node_properties(neo4j_session):
    queries = get_audit_queries()

    records = neo4j_session.run(queries[0]).data()

    assert records == [], f"Nodes with missing properties: {records}"


@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running.",
)
def test_live_audit_2_relationship_provenance(neo4j_session):
    queries = get_audit_queries()

    records = neo4j_session.run(queries[1]).data()

    assert records == [], f"Relationships missing provenance: {records}"


@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running.",
)
def test_live_audit_3_message_references(neo4j_session):
    queries = get_audit_queries()

    records = neo4j_session.run(queries[2]).data()

    assert records == [], f"Relationships with missing Message references: {records}"
@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running.",
)
def test_live_audit_4_relationship_endpoint_labels(neo4j_session):
    queries = get_audit_queries()

    assert len(queries) == 8

    records = neo4j_session.run(queries[3]).data()

    assert records == [], (
        f"Relationships with invalid endpoint labels: {records}"
    )
@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running.",
)
def test_live_audit_5_utc_timestamp_storage(neo4j_session):
    queries = get_audit_queries()

    assert len(queries) == 8

    records = neo4j_session.run(queries[4]).data()

    assert records == [], (
        f"Non-UTC or incorrectly stored timestamps: {records}"
    )
@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running.",
)
def test_live_audit_6_source_relationship_timestamp_consistency(
    neo4j_session,
):
    queries = get_audit_queries()

    assert len(queries) == 8

    records = neo4j_session.run(queries[5]).data()

    assert records == [], (
        f"Relationship and source Message timestamp differences: {records}"
    )
@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running.",
)
def test_live_audit_8_duplicate_relationships(neo4j_session):
    queries = get_audit_queries()

    assert len(queries) == 8

    records = neo4j_session.run(queries[7]).data()

    assert records == [], (
        f"Possible duplicate relationships requiring review: {records}"
    )