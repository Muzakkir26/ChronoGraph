from pathlib import Path

from graph.schema_init import load_cypher_statements


AUDIT_FILE = (
    Path(__file__).resolve().parents[1]
    / "graph"
    / "audits.cypher"
)


def load_audits():
    return AUDIT_FILE.read_text(encoding="utf-8").lower()


def test_audit_file_contains_all_seven_audits():
    content = load_audits()

    for number in range(1, 9):
        assert f"audit {number}:" in content


def test_audit_file_contains_seven_executable_queries():
    queries = load_cypher_statements(AUDIT_FILE)
    assert len(queries) == 8

def test_node_audit_checks_required_properties():
    content = load_audits()

    assert "n:person" in content
    assert "n:technology" in content
    assert "n:decision" in content
    assert "n:message" in content
    assert "n.timestamp is null" in content


def test_relationship_audit_checks_provenance():
    content = load_audits()

    assert "r.source_id is null" in content
    assert "r.timestamp is null" in content


def test_source_audit_checks_message_reference():
    content = load_audits()

    assert "m:message" in content
    assert "id: r.source_id" in content
    assert "missing_source_id" in content


def test_endpoint_audit_covers_all_eight_relationships():
    content = load_audits()

    relationships = [
        "authored",
        "made",
        "affects",
        "evidenced_by",
        "supersedes",
        "mentions",
        "advocated_for",
        "argued_against",
    ]

    for relationship in relationships:
        assert f'when "{relationship}" then' in content

    assert "labels(s)" in content
    assert "labels(o)" in content
    assert "else true" in content


def test_temporal_audit_checks_utc_storage():
    content = load_audits()

    assert "zoned datetime not null" in content
    assert "offsetseconds <> 0" in content
    assert "union all" in content
    assert '"message" as record_type' in content
    assert '"relationship" as record_type' in content


def test_source_relationship_timestamp_consistency():
    content = load_audits()

    assert "match (m:message {id: r.source_id})" in content
    assert "r.timestamp <> m.timestamp" in content
    assert "relationship_timestamp" in content
    assert "message_timestamp" in content


def test_audit_queries_do_not_modify_graph():
    content = load_audits()

    assert "create " not in content
    assert "merge " not in content
    assert "delete " not in content
    assert "set " not in content
def test_duplicate_entity_audit_checks_person_and_technology_names():
    content = load_audits()

    assert "audit 7:" in content
    assert "match (n:person)" in content
    assert "match (n:technology)" in content
    assert "tolower(trim(n.name))" in content
    assert "duplicate_count > 1" in content
    assert "entity_ids" in content
def test_duplicate_relationship_audit_checks_type_endpoints_and_source():
    content = load_audits()

    assert "audit 8:" in content
    assert "match (s)-[r]->(o)" in content
    assert "type(r) as relationship_type" in content
    assert "s.id as subject_id" in content
    assert "o.id as object_id" in content
    assert "r.source_id as source_id" in content
    assert "count(r) as duplicate_count" in content
    assert "where duplicate_count > 1" in content
    assert "collect(elementid(r))" in content