"""Graph schema description given to the LLM when it writes Cypher.

Labels and relation types come from graph.models so the prompt always matches
the contract the loader enforces.
"""

from __future__ import annotations

from graph.models import ALLOWED_ACTIONS, ALLOWED_LABELS, ALLOWED_RELATIONS

NODE_PROPERTIES = {
    "Person": ["id", "name", "role"],
    "Technology": ["id", "name", "category"],
    "Decision": ["id", "summary", "status", "timestamp"],
    "Message": ["id", "source", "channel_or_repo", "author", "timestamp", "text", "url"],
}

# (start label, relation, end label)
RELATIONSHIP_PATTERNS = [
    ("Person", "AUTHORED", "Message"),
    ("Person", "MADE", "Decision"),
    ("Person", "ADVOCATED_FOR", "Technology"),
    ("Person", "ARGUED_AGAINST", "Technology"),
    ("Decision", "EVIDENCED_BY", "Message"),
    ("Decision", "AFFECTS", "Technology"),
    ("Decision", "SUPERSEDES", "Decision"),
    ("Message", "MENTIONS", "Technology"),
    ("Message", "MENTIONS", "Person"),
]

RELATIONSHIP_PROPERTIES = ["timestamp", "source_id"]  # AFFECTS also has "action"


def schema_text() -> str:
    """Return a compact plain-text schema for prompts."""
    lines = ["Node labels and properties:"]
    for label in ALLOWED_LABELS:
        lines.append(f"  (:{label} {{{', '.join(NODE_PROPERTIES[label])}}})")
    lines.append("Relationships (every relationship has timestamp and source_id):")
    for start, rel, end in RELATIONSHIP_PATTERNS:
        lines.append(f"  (:{start})-[:{rel}]->(:{end})")
    lines.append(f"AFFECTS.action is one of: {', '.join(ALLOWED_ACTIONS)}")
    lines.append("Timestamps are ISO-8601 UTC strings; compare them as strings or with datetime().")
    lines.append("Node ids are lowercase slugs, e.g. 'aws', 'postgresql', 'kubernetes'.")
    return "\n".join(lines)


__all__ = ["ALLOWED_LABELS", "ALLOWED_RELATIONS", "schema_text", "RELATIONSHIP_PATTERNS"]
