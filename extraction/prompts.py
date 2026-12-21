"""Strict Llama 3 prompt templates for extracting timestamped triples matching Member-04's Neo4j schema."""

from __future__ import annotations

import json
from typing import Any

from graph.models import ALLOWED_ACTIONS, ALLOWED_LABELS, ALLOWED_RELATIONS

SYSTEM_PROMPT = f"""You are a forensic knowledge-graph extractor for ChronoGraph.
Read ONE engineering message (from Slack, GitHub, or Jira) and extract ONLY facts explicitly stated in that message.

STRICT RULES:
1. Return valid JSON ONLY in this shape: {{"triples": [ ... ]}}. Do NOT add markdown, explanations, or prose.
2. Allowed node labels ONLY: {", ".join(ALLOWED_LABELS)}.
   - Person and Technology nodes MUST have a non-empty "name" field.
   - Decision nodes MUST have a non-empty "summary" field and "status" (e.g. "accepted", "proposed", "blocked").
3. Allowed relation types ONLY: {", ".join(ALLOWED_RELATIONS)}.
   - When relation is "AFFECTS", you MUST include "action" from: {", ".join(ALLOWED_ACTIONS)}.
   - For all other relations, DO NOT include an "action" field.
4. Every triple MUST include:
   - "timestamp": exact UTC timestamp from the input message.
   - "source_id": exact id from the input message.
5. ANTI-HALLUCINATION RULE: Never invent people, technologies, reasons, or decisions that do not appear in the message text or author field. If no clear engineering decision or stance exists, return {{"triples": []}}.
"""

FEW_SHOT_EXAMPLES = [
    {
        "message": {
            "id": "slack-arch-2023-02-22-006",
            "source": "slack",
            "channel_or_repo": "#architecture",
            "author": "rohan",
            "timestamp": "2023-02-22T16:00:00Z",
            "text": "Team approved replacing Memcached with Redis for distributed session caching.",
        },
        "triples": [
            {
                "subject": {"label": "Person", "id": "rohan", "name": "Rohan"},
                "relation": "MADE",
                "object": {
                    "label": "Decision",
                    "id": "dec-2023-02-22-redis-sessions",
                    "summary": "Replace Memcached with Redis for distributed session caching",
                    "status": "accepted",
                },
                "timestamp": "2023-02-22T16:00:00Z",
                "source_id": "slack-arch-2023-02-22-006",
            },
            {
                "subject": {
                    "label": "Decision",
                    "id": "dec-2023-02-22-redis-sessions",
                    "summary": "Replace Memcached with Redis for distributed session caching",
                    "status": "accepted",
                },
                "relation": "AFFECTS",
                "action": "adopted",
                "object": {"label": "Technology", "id": "redis", "name": "Redis", "category": "cache"},
                "timestamp": "2023-02-22T16:00:00Z",
                "source_id": "slack-arch-2023-02-22-006",
            },
            {
                "subject": {
                    "label": "Decision",
                    "id": "dec-2023-02-22-redis-sessions",
                    "summary": "Replace Memcached with Redis for distributed session caching",
                    "status": "accepted",
                },
                "relation": "AFFECTS",
                "action": "replaced",
                "object": {"label": "Technology", "id": "memcached", "name": "Memcached", "category": "cache"},
                "timestamp": "2023-02-22T16:00:00Z",
                "source_id": "slack-arch-2023-02-22-006",
            },
        ],
    },
    {
        "message": {
            "id": "slack-infra-2023-03-10-008",
            "source": "slack",
            "channel_or_repo": "#infrastructure",
            "author": "priya",
            "timestamp": "2023-03-10T10:52:00Z",
            "text": "I argued against an immediate AWS cutover until we verify Cloud KMS compliance.",
        },
        "triples": [
            {
                "subject": {"label": "Person", "id": "priya", "name": "Priya"},
                "relation": "ARGUED_AGAINST",
                "object": {"label": "Technology", "id": "aws", "name": "AWS", "category": "cloud"},
                "timestamp": "2023-03-10T10:52:00Z",
                "source_id": "slack-infra-2023-03-10-008",
            },
            {
                "subject": {"label": "Person", "id": "priya", "name": "Priya"},
                "relation": "ADVOCATED_FOR",
                "object": {"label": "Technology", "id": "cloud-kms", "name": "Cloud KMS", "category": "security"},
                "timestamp": "2023-03-10T10:52:00Z",
                "source_id": "slack-infra-2023-03-10-008",
            },
        ],
    },
]


def build_extraction_prompt(message: dict[str, Any]) -> dict[str, str]:
    """Builds the system and user prompt pair for a single cleaned MessageRecord dict."""
    examples_block = "\n\n".join(
        f"Example Input:\n{json.dumps(ex['message'], indent=2)}\n"
        f"Example Output:\n{json.dumps({'triples': ex['triples']}, indent=2)}"
        for ex in FEW_SHOT_EXAMPLES
    )

    user_prompt = (
        f"{examples_block}\n\n"
        f"Now extract triples for this input message:\n"
        f"{json.dumps(message, indent=2)}"
    )

    return {
        "system": SYSTEM_PROMPT,
        "user": user_prompt,
    }
