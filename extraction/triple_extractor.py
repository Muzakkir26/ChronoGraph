"""Extracts timestamped knowledge-graph triples using Llama 3 (Ollama) with a deterministic offline fallback."""

from __future__ import annotations

import re
from typing import Any

from pydantic import ValidationError

from extraction.llm_client import OllamaClient
from extraction.prompts import build_extraction_prompt
from graph.models import ExtractionRecord, Triple, normalize_id

KNOWN_TECHNOLOGIES = [
    ("AWS", "aws", "cloud"),
    ("GCP", "gcp", "cloud"),
    ("GKE", "gke", "orchestration"),
    ("EKS", "eks", "orchestration"),
    ("Cloud SQL", "cloud-sql", "database"),
    ("Cloud KMS", "cloud-kms", "security"),
    ("BigQuery", "bigquery", "analytics"),
    ("Memcached", "memcached", "cache"),
    ("Redis", "redis", "cache"),
    ("Flask", "flask", "backend"),
    ("FastAPI", "fastapi", "backend"),
    ("Terraform", "terraform", "iac"),
    ("MongoDB", "mongodb", "database"),
    ("PostgreSQL", "postgresql", "database"),
    ("Neo4j", "neo4j", "database"),
    ("Ollama", "ollama", "llm-runtime"),
    ("Llama 3", "llama-3", "llm"),
    ("LangChain", "langchain", "framework"),
    ("Airflow", "airflow", "orchestration"),
    ("Next.js", "next-js", "frontend"),
    ("React Flow", "react-flow", "visualization"),
    ("Tailwind CSS", "tailwind-css", "styling"),
]

_DECISION_CUES = (
    "approved",
    "decided",
    "adopted",
    "adopt",
    "replaced",
    "replace",
    "finalized",
    "mandated",
    "selected",
    "cutover",
    "migrate",
    "migrated",
    "switch",
)
_NEGATIVE_CUES = (
    "argued against",
    "block",
    "against",
    "rejected",
    "reject",
    "hurting",
    "jumped",
    "spike",
    "dropping",
    "struggles",
    "lacked",
    "failed",
    "decommission",
    "remove",
)
_POSITIVE_CUES = (
    "advocate",
    "recommend",
    "saves",
    "approved",
    "adopted",
    "adopt",
    "selected",
    "resolved",
    "live",
    "zero downtime",
    "zero-downtime",
)


def _find_mentioned_technologies(text: str) -> list[tuple[str, str, str]]:
    """Returns technologies explicitly mentioned in the message text."""
    found: list[tuple[str, str, str]] = []
    for name, tech_id, category in KNOWN_TECHNOLOGIES:
        pattern = r"\b" + re.escape(name) + r"\b"
        if re.search(pattern, text, flags=re.IGNORECASE):
            found.append((name, tech_id, category))
    return found


def _infer_tech_action(text_lower: str, tech_name: str) -> str:
    """Determines adopted/replaced/rejected/evaluated action for a technology inside a decision."""
    tech_lower = tech_name.lower()
    if f"from {tech_lower}" in text_lower or f"replacing {tech_lower}" in text_lower or f"replace {tech_lower}" in text_lower:
        return "replaced"
    if f"reject {tech_lower}" in text_lower or f"rejected {tech_lower}" in text_lower or f"remove experimental {tech_lower}" in text_lower:
        return "rejected"
    if "evaluated" in text_lower or "benchmark" in text_lower:
        return "evaluated"
    if any(word in text_lower for word in ("decommission", "off aws", "migrate from aws")):
        if tech_lower in ("aws", "eks", "memcached", "flask"):
            return "replaced"
    return "adopted"


def rule_based_extract(message: dict[str, Any]) -> list[dict[str, Any]]:
    """Deterministic fallback extractor used when local Ollama is offline or unavailable."""
    msg_id = normalize_id(message["id"])
    author_id = normalize_id(message["author"])
    author_name = message["author"].strip().title()
    timestamp = message["timestamp"]
    text = message["text"]
    text_lower = text.lower()

    person_node = {"label": "Person", "id": author_id, "name": author_name}
    message_node = {"label": "Message", "id": msg_id, "summary": text[:120]}

    triples: list[dict[str, Any]] = [
        {
            "subject": person_node,
            "relation": "AUTHORED",
            "object": message_node,
            "timestamp": timestamp,
            "source_id": msg_id,
        }
    ]

    mentioned_techs = _find_mentioned_technologies(text)
    has_decision = any(cue in text_lower for cue in _DECISION_CUES)

    if has_decision and mentioned_techs:
        decision_id = f"dec-{msg_id}"
        decision_node = {
            "label": "Decision",
            "id": decision_id,
            "summary": text,
            "status": "accepted" if "block" not in text_lower else "blocked",
        }
        triples.append({
            "subject": person_node,
            "relation": "MADE",
            "object": decision_node,
            "timestamp": timestamp,
            "source_id": msg_id,
        })
        triples.append({
            "subject": decision_node,
            "relation": "EVIDENCED_BY",
            "object": message_node,
            "timestamp": timestamp,
            "source_id": msg_id,
        })
        for tech_name, tech_id, category in mentioned_techs:
            triples.append({
                "subject": decision_node,
                "relation": "AFFECTS",
                "action": _infer_tech_action(text_lower, tech_name),
                "object": {"label": "Technology", "id": tech_id, "name": tech_name, "category": category},
                "timestamp": timestamp,
                "source_id": msg_id,
            })

    for tech_name, tech_id, category in mentioned_techs:
        tech_node = {"label": "Technology", "id": tech_id, "name": tech_name, "category": category}
        triples.append({
            "subject": message_node,
            "relation": "MENTIONS",
            "object": tech_node,
            "timestamp": timestamp,
            "source_id": msg_id,
        })

        # Add Person stance edge when clear sentiment cues appear
        is_neg = any(cue in text_lower for cue in _NEGATIVE_CUES) and (
            tech_name.lower() in ("aws", "memcached", "flask", "mongodb")
            or f"against {tech_name.lower()}" in text_lower
        )
        if is_neg:
            triples.append({
                "subject": person_node,
                "relation": "ARGUED_AGAINST",
                "object": tech_node,
                "timestamp": timestamp,
                "source_id": msg_id,
            })
        elif any(cue in text_lower for cue in _POSITIVE_CUES) and tech_name.lower() not in ("aws", "memcached", "flask", "mongodb"):
            triples.append({
                "subject": person_node,
                "relation": "ADVOCATED_FOR",
                "object": tech_node,
                "timestamp": timestamp,
                "source_id": msg_id,
            })

    return triples


def _filter_valid_triples(raw_triples: list[dict[str, Any]], message: dict[str, Any]) -> list[dict[str, Any]]:
    """Keeps only triples passing Member-04's Triple Pydantic contract."""
    valid_triples: list[dict[str, Any]] = []
    for raw in raw_triples:
        if not isinstance(raw, dict):
            continue
        candidate = dict(raw)
        candidate.setdefault("timestamp", message["timestamp"])
        candidate.setdefault("source_id", message["id"])
        try:
            triple = Triple.model_validate(candidate)
            valid_triples.append(triple.model_dump(mode="json", exclude_none=True))
        except ValidationError:
            continue
    return valid_triples


def extract_triples_for_message(
    message: dict[str, Any],
    llm_client: OllamaClient | None = None,
    use_llm: bool = True,
) -> dict[str, Any]:
    """Extracts validated triples from one message via Ollama Llama 3 or deterministic fallback."""
    client = llm_client or OllamaClient()
    mode = "fallback"
    raw_triples: list[dict[str, Any]] = []

    if use_llm and client.is_available():
        prompts = build_extraction_prompt(message)
        llm_result = client.generate_triples(prompts["system"], prompts["user"])
        if llm_result["success"] and llm_result["triples"]:
            valid_llm_triples = _filter_valid_triples(llm_result["triples"], message)
            if valid_llm_triples:
                raw_triples = valid_llm_triples
                mode = "ollama"

    if not raw_triples:
        raw_triples = _filter_valid_triples(rule_based_extract(message), message)
        mode = "fallback"

    record = ExtractionRecord.model_validate({"message": message, "triples": raw_triples})
    return {
        "extraction_mode": mode,
        **record.model_dump(mode="json", exclude_none=True),
    }
