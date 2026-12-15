"""Turns Neo4j result rows into dated, cited facts in time order."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping, Optional

from graph.models import parse_utc_timestamp


@dataclass(frozen=True)
class TimelineFact:
    timestamp: Optional[datetime]
    fact: str
    source_id: Optional[str]
    text: Optional[str] = None

    @property
    def date(self) -> str:
        return self.timestamp.date().isoformat() if self.timestamp else "undated"

    def as_line(self) -> str:
        cite = f" [{self.source_id}]" if self.source_id else ""
        quote = f' — "{self.text}"' if self.text else ""
        return f"{self.date}: {self.fact}{cite}{quote}"


def _to_datetime(value: Any) -> Optional[datetime]:
    if value is None or value == "":
        return None
    if hasattr(value, "to_native"):  # neo4j.time.DateTime
        value = value.to_native()
    if isinstance(value, datetime) and value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    try:
        return parse_utc_timestamp(value if isinstance(value, datetime) else str(value))
    except ValueError:
        return None


def _fact_text(row: Mapping[str, Any]) -> str:
    if row.get("fact"):
        return str(row["fact"])
    skip = {"timestamp", "source_id", "text"}
    parts = [f"{k}={v}" for k, v in row.items() if k not in skip and v is not None]
    return ", ".join(parts) or "(no detail)"


def build_timeline(rows: Iterable[Mapping[str, Any]]) -> list[TimelineFact]:
    """Sort rows by timestamp (undated last) and drop exact duplicates."""
    seen: set[tuple] = set()
    facts: list[TimelineFact] = []
    for row in rows:
        fact = TimelineFact(
            timestamp=_to_datetime(row.get("timestamp")),
            fact=_fact_text(row),
            source_id=row.get("source_id"),
            text=row.get("text"),
        )
        key = (fact.timestamp, fact.fact, fact.source_id)
        if key in seen:
            continue
        seen.add(key)
        facts.append(fact)

    far_future = datetime.max.replace(tzinfo=timezone.utc)
    return sorted(facts, key=lambda f: f.timestamp or far_future)


def format_timeline(facts: list[TimelineFact]) -> str:
    if not facts:
        return "(no facts found)"
    return "\n".join(f"- {f.as_line()}" for f in facts)
