from pathlib import Path


AUDIT_FILE = (
    Path(__file__).resolve().parents[1]
    / "graph"
    / "audits.cypher"
)


def load_audits():
    return AUDIT_FILE.read_text(encoding="utf-8").lower()


def test_audit_file_contains_all_three_audits():
    content = load_audits()

    assert "audit 1:" in content
    assert "audit 2:" in content
    assert "audit 3:" in content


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


def test_audit_queries_do_not_modify_graph():
    content = load_audits()

    assert "create " not in content
    assert "merge " not in content
    assert "delete " not in content
    assert "set " not in content