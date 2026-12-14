"""Apply Week 1 Neo4j constraints and indexes from graph/schema.cypher."""

from __future__ import annotations

import os
from pathlib import Path


def load_cypher_statements(schema_path: Path) -> list[str]:
    """Split a .cypher file into executable statements, stripping // comments."""
    lines = [
        line
        for line in schema_path.read_text(encoding="utf-8").splitlines()
        if not line.strip().startswith("//")
    ]
    raw = "\n".join(lines)
    return [stmt.strip() for stmt in raw.split(";") if stmt.strip()]


def apply_schema(schema_path: Path | None = None) -> tuple[int, int]:
    """Execute schema statements and return (constraint_count, index_count)."""
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass

    from neo4j import GraphDatabase

    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "password")

    if schema_path is None:
        schema_path = Path(__file__).resolve().parent / "schema.cypher"

    statements = load_cypher_statements(schema_path)

    with GraphDatabase.driver(uri, auth=(user, password)) as driver:
        driver.verify_connectivity()
        with driver.session() as session:
            for stmt in statements:
                session.run(stmt).consume()
            constraints = session.run("SHOW CONSTRAINTS").data()
            indexes = session.run("SHOW INDEXES").data()

    return len(constraints), len(indexes)


if __name__ == "__main__":
    c_count, i_count = apply_schema()
    print(f"Schema applied successfully: {c_count} constraints, {i_count} indexes active.")
