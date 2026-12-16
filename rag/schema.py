"""Graph schema description given to the LLM when it writes Cypher.

Labels, relation types and endpoints come from graph.models, and property
names match what graph/data_loader.py writes, so the prompt always describes
the graph that is actually loaded.
"""

from __future__ import annotations

from graph.models import (
    ALLOWED_ACTIONS,
    ALLOWED_LABELS,
    ALLOWED_RELATION_ENDPOINTS,
    ALLOWED_RELATIONS,
    EntityRef,
    MessageRecord,
)

# Properties the loader sets on each label. Message nodes get every
# MessageRecord field; the other labels use the EntityRef fields below.
NODE_PROPERTIES: dict[str, list[str]] = {
    "Person": ["id", "name", "role"],
    "Technology": ["id", "name", "category"],
    "Decision": ["id", "summary", "status"],
    "Message": list(MessageRecord.model_fields),
}

# (start label, relation, end label), expanded from the contract endpoints.
RELATIONSHIP_PATTERNS: list[tuple[str, str, str]] = [
    (start, rel, end)
    for rel, (starts, ends) in ALLOWED_RELATION_ENDPOINTS.items()
    for start in starts
    for end in ends
]

# Every relationship has these; AFFECTS also has "action".
RELATIONSHIP_PROPERTIES = ["timestamp", "source_id"]


def entity_property_names() -> set[str]:
    """Property names an EntityRef node can carry (label is not stored)."""
    return set(EntityRef.model_fields) - {"label"}


def schema_text() -> str:
    """Return a compact plain-text schema for prompts."""
    lines = ["Node labels and properties:"]
    for label in ALLOWED_LABELS:
        lines.append(f"  (:{label} {{{', '.join(NODE_PROPERTIES[label])}}})")
    lines.append("Relationships (every relationship has timestamp and source_id):")
    for start, rel, end in RELATIONSHIP_PATTERNS:
        lines.append(f"  (:{start})-[:{rel}]->(:{end})")
    lines.append(f"Only AFFECTS has an action property, one of: {', '.join(ALLOWED_ACTIONS)}")
    lines.append("Decision nodes have no timestamp: use the timestamp of the relationship.")
    lines.append(
        "timestamp values are Neo4j DateTime (UTC), not strings: filter with "
        "r.timestamp.year = 2023 or r.timestamp >= datetime('2023-01-01T00:00:00Z')."
    )
    lines.append("source_id is the id of the Message the fact came from.")
    lines.append("Node ids are lowercase slugs, e.g. 'aws', 'postgresql', 'kubernetes'.")
    return "\n".join(lines)


__all__ = [
    "ALLOWED_LABELS",
    "ALLOWED_RELATIONS",
    "NODE_PROPERTIES",
    "RELATIONSHIP_PATTERNS",
    "entity_property_names",
    "schema_text",
]
