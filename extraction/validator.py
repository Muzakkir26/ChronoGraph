"""Anti-hallucination and schema validator for extracted knowledge-graph triples."""

from __future__ import annotations

import re
from typing import Any

from pydantic import ValidationError

from graph.models import EntityRef, ExtractionRecord, MessageRecord, Triple, normalize_id

_TECH_TEXT_ALIASES = {
    "postgresql": ("postgresql", "postgres"),
    "kubernetes": ("kubernetes", "k8s"),
    "next-js": ("next.js", "nextjs", "next-js"),
    "cloud-sql": ("cloud sql", "cloud-sql"),
    "cloud-kms": ("cloud kms", "cloud-kms", "kms"),
    "llama-3": ("llama 3", "llama3", "llama-3"),
    "react-flow": ("react flow", "react-flow"),
    "tailwind-css": ("tailwind css", "tailwind", "tailwind-css"),
}


def _term_in_text(term: str, text: str) -> bool:
    """Case-insensitive boundary check confirming a term is grounded in raw text."""
    if not term:
        return False
    pattern = r"(?<![a-z0-9])" + re.escape(term.lower()) + r"(?![a-z0-9])"
    return bool(re.search(pattern, text.lower()))


def is_entity_grounded(entity: EntityRef, message: MessageRecord) -> tuple[bool, str | None]:
    """Verifies an extracted entity actually comes from the source message."""
    if entity.label == "Person":
        author_id = normalize_id(message.author)
        if entity.id == author_id:
            return True, None
        if entity.name and _term_in_text(entity.name, message.text):
            return True, None
        if _term_in_text(entity.id, message.text):
            return True, None
        return False, f"Hallucinated Person '{entity.name or entity.id}' not in author or text"

    if entity.label == "Technology":
        candidates = list(_TECH_TEXT_ALIASES.get(entity.id, ()))
        if entity.name:
            candidates.append(entity.name)
        candidates.append(entity.id)
        if any(_term_in_text(alias, message.text) for alias in candidates):
            return True, None
        return False, f"Hallucinated Technology '{entity.name or entity.id}' not mentioned in text"

    if entity.label == "Message":
        if entity.id != message.id:
            return False, f"Message node id '{entity.id}' does not match '{message.id}'"
        return True, None

    if entity.label == "Decision":
        # Decision summary must share at least one meaningful keyword with the message text
        words = [w for w in re.findall(r"[a-z0-9]{4,}", (entity.summary or "").lower())]
        if not words or any(_term_in_text(w, message.text) for w in words):
            return True, None
        return False, "Hallucinated Decision summary shares no keywords with message text"

    return False, f"Unsupported label '{entity.label}'"


def validate_extraction_record(raw_record: dict[str, Any]) -> dict[str, Any]:
    """Validates schema compliance and filters out hallucinated or mismatched triples."""
    message = MessageRecord.model_validate(raw_record["message"])
    raw_triples = raw_record.get("triples", [])

    kept_triples: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for raw_triple in raw_triples:
        try:
            triple = Triple.model_validate(raw_triple)
        except ValidationError as exc:
            rejected.append({"triple": raw_triple, "reason": exc.errors()[0]["msg"]})
            continue

        if triple.source_id != message.id:
            rejected.append({
                "triple": raw_triple,
                "reason": f"source_id '{triple.source_id}' does not match '{message.id}'",
            })
            continue

        if triple.timestamp != message.timestamp:
            rejected.append({
                "triple": raw_triple,
                "reason": "Triple timestamp does not match source message timestamp",
            })
            continue

        subj_ok, subj_err = is_entity_grounded(triple.subject, message)
        if not subj_ok:
            rejected.append({"triple": raw_triple, "reason": subj_err})
            continue

        obj_ok, obj_err = is_entity_grounded(triple.object, message)
        if not obj_ok:
            rejected.append({"triple": raw_triple, "reason": obj_err})
            continue

        kept_triples.append(triple.model_dump(mode="json", exclude_none=True))

    verified_record = ExtractionRecord.model_validate({
        "message": message.model_dump(mode="json"),
        "triples": kept_triples,
    })

    return {
        "record": verified_record.model_dump(mode="json", exclude_none=True),
        "kept_count": len(kept_triples),
        "rejected_count": len(rejected),
        "rejected": rejected,
    }
