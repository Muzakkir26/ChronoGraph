"""Strict Week 1 data contract models for Member-03 -> Member-04 integration."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

ALLOWED_LABELS = ("Person", "Technology", "Decision", "Message")
ALLOWED_RELATIONS = (
    "AUTHORED",
    "MADE",
    "AFFECTS",
    "EVIDENCED_BY",
    "SUPERSEDES",
    "MENTIONS",
    "ADVOCATED_FOR",
    "ARGUED_AGAINST",
)
ALLOWED_ACTIONS = ("adopted", "replaced", "rejected", "evaluated")
ALLOWED_RELATION_ENDPOINTS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "AUTHORED": (("Person",), ("Message",)),
    "MADE": (("Person",), ("Decision",)),
    "AFFECTS": (("Decision",), ("Technology",)),
    "EVIDENCED_BY": (("Decision",), ("Message",)),
    "SUPERSEDES": (("Decision",), ("Decision",)),
    "MENTIONS": (("Message",), ("Person", "Technology")),
    "ADVOCATED_FOR": (("Person",), ("Technology",)),
    "ARGUED_AGAINST": (("Person",), ("Technology",)),
}

NodeLabel = Literal["Person", "Technology", "Decision", "Message"]
RelationType = Literal[
    "AUTHORED",
    "MADE",
    "AFFECTS",
    "EVIDENCED_BY",
    "SUPERSEDES",
    "MENTIONS",
    "ADVOCATED_FOR",
    "ARGUED_AGAINST",
]
DecisionAction = Literal["adopted", "replaced", "rejected", "evaluated"]
MessageSource = Literal["slack", "github", "jira"]

_TECH_ALIASES = {
    "postgres": "postgresql",
    "postgresql": "postgresql",
    "k8s": "kubernetes",
    "nextjs": "next-js",
    "next.js": "next-js",
}


def normalize_id(raw: str, label: Optional[str] = None) -> str:
    """Normalize an entity identifier into a stable lowercase slug."""
    cleaned = raw.strip().lower()
    if label == "Technology" and cleaned in _TECH_ALIASES:
        return _TECH_ALIASES[cleaned]
    slug = re.sub(r"[^a-z0-9._-]+", "-", cleaned).strip("-")
    if not slug:
        raise ValueError(f"Identifier '{raw}' produces an empty slug")
    return slug


def parse_utc_timestamp(value: str | datetime) -> datetime:
    """Parse an ISO-8601 timestamp and require explicit timezone info."""
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str) and value.strip():
        raw = value.strip()
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
    else:
        raise ValueError("Timestamp must be a non-empty ISO-8601 string")

    if dt.tzinfo is None:
        raise ValueError("Timestamp must include a timezone offset or 'Z' (UTC)")
    return dt.astimezone(timezone.utc)


class MessageRecord(BaseModel):
    """Original source message retained for provenance and UI citation highlighting."""

    id: str = Field(..., min_length=1)
    source: MessageSource
    channel_or_repo: str = Field(..., min_length=1)
    author: str = Field(..., min_length=1)
    timestamp: datetime
    text: str = Field(..., min_length=1)
    url: Optional[str] = None

    @field_validator("timestamp", mode="before")
    @classmethod
    def _validate_ts(cls, v: str | datetime) -> datetime:
        return parse_utc_timestamp(v)

    @field_validator("id", "author", mode="before")
    @classmethod
    def _normalize_ids(cls, v: str) -> str:
        return normalize_id(v)


class EntityRef(BaseModel):
    """Node reference in an extracted triple."""

    label: NodeLabel
    id: str = Field(..., min_length=1)
    name: Optional[str] = None
    summary: Optional[str] = None
    status: Optional[str] = None
    category: Optional[str] = None
    role: Optional[str] = None

    @model_validator(mode="after")
    def _normalize_entity(self) -> "EntityRef":
        self.id = normalize_id(self.id, label=self.label)
        if self.label == "Decision" and not self.summary:
            raise ValueError("Decision nodes must include a non-empty 'summary'")
        if self.label in ("Person", "Technology") and not self.name:
            raise ValueError(f"{self.label} nodes must include a non-empty 'name'")
        return self


class Triple(BaseModel):
    """Validated timestamped triple linking two schema-compliant nodes."""

    subject: EntityRef
    relation: RelationType
    object: EntityRef
    timestamp: datetime
    source_id: str = Field(..., min_length=1)
    action: Optional[DecisionAction] = None

    @field_validator("timestamp", mode="before")
    @classmethod
    def _validate_ts(cls, v: str | datetime) -> datetime:
        return parse_utc_timestamp(v)

    @field_validator("source_id", mode="before")
    @classmethod
    def _norm_source(cls, v: str) -> str:
        return normalize_id(v)

    @model_validator(mode="after")
    def _validate_relation_rules(self) -> "Triple":
        allowed_subjs, allowed_objs = ALLOWED_RELATION_ENDPOINTS[self.relation]
        if self.subject.label not in allowed_subjs or self.object.label not in allowed_objs:
            raise ValueError(
                f"{self.relation} requires subject in {allowed_subjs} and object in {allowed_objs}, "
                f"got ({self.subject.label})-[:{self.relation}]->({self.object.label})"
            )
        if self.relation == "AFFECTS" and self.action is None:
            raise ValueError("AFFECTS relationships require an 'action' field")
        if self.relation != "AFFECTS" and self.action is not None:
            raise ValueError("'action' is only valid on AFFECTS relationships")
        return self


class ExtractionRecord(BaseModel):
    """One cleaned source message paired with all triples extracted from it."""

    message: MessageRecord
    triples: list[Triple] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_source_consistency(self) -> "ExtractionRecord":
        for triple in self.triples:
            if triple.source_id != self.message.id:
                raise ValueError(
                    f"Triple source_id '{triple.source_id}' does not match message.id '{self.message.id}'"
                )
        return self
