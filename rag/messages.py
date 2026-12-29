"""The original Slack, GitHub and Jira messages behind the citations of an answer.

The LLM writes the query an answer is built from, so its rows may leave out the message
text and never say who wrote it or where. The cited messages are therefore read again
with a fixed query, and the citation card shows what is stored, not what the LLM selected.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Iterable, Mapping, Optional, get_args

from graph.models import MessageSource
from rag.cypher_guard import validate_cypher
from rag.graph_client import GraphReader
from rag.timeline import to_datetime

SOURCES = get_args(MessageSource)

# Source ids come from rows of an LLM-written query, so check them before quoting them in Cypher.
_SOURCE_ID = re.compile(r"[A-Za-z0-9._-]+")
_PULL_REQUEST = re.compile(r"/pull/(\d+)")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


@dataclass(frozen=True)
class SourceMessage:
    id: str
    source: str  # "slack", "github" or "jira"
    channel_or_repo: str
    author: str
    timestamp: datetime
    text: str
    url: Optional[str] = None

    @property
    def label(self) -> str:
        """Short name for a citation: "Slack #infra, 14 Mar", "Jira OPS-212", "GitHub PR #88"."""
        if self.source == "slack":
            return f"Slack {self.channel_or_repo}, {self.timestamp.day} {_MONTHS[self.timestamp.month - 1]}"
        if self.source == "jira":
            return f"Jira {self.channel_or_repo}"
        pull = _PULL_REQUEST.search(self.url or "")
        return f"GitHub PR #{pull.group(1)}" if pull else f"GitHub {self.channel_or_repo}"


def usable_ids(source_ids: Iterable[Any]) -> list[str]:
    """Unique ids that are safe to quote in Cypher, in their original order."""
    return [s for s in dict.fromkeys(source_ids) if isinstance(s, str) and _SOURCE_ID.fullmatch(s)]


def messages_query(source_ids: Iterable[Any]) -> Optional[str]:
    """Query for these messages, or None if no id is usable."""
    ids = usable_ids(source_ids)
    if not ids:
        return None
    id_list = ", ".join(f"'{s}'" for s in ids)
    query = (
        f"MATCH (m:Message) WHERE m.id IN [{id_list}]\n"
        "OPTIONAL MATCH (p:Person)-[:AUTHORED]->(m)\n"
        "WITH m, head(collect(p.name)) AS author_name\n"
        "RETURN m.id AS id, m.source AS source, m.channel_or_repo AS channel_or_repo, "
        "coalesce(author_name, m.author) AS author, m.timestamp AS timestamp, "
        "m.text AS text, m.url AS url\n"
        f"LIMIT {len(ids)}"
    )
    return validate_cypher(query, max_rows=len(ids))


def messages_from_rows(rows: Iterable[Mapping[str, Any]]) -> dict[str, SourceMessage]:
    """Messages by id. Incomplete rows and unknown sources are skipped."""
    messages: dict[str, SourceMessage] = {}
    required = ("id", "channel_or_repo", "author", "text")
    for row in rows:
        timestamp = to_datetime(row.get("timestamp"))
        if timestamp is None or row.get("source") not in SOURCES:
            continue
        if any(not row.get(name) for name in required):
            continue
        url = row.get("url")
        # The UI turns the url into a link, so only web addresses are passed on.
        if not (isinstance(url, str) and url.lower().startswith(("http://", "https://"))):
            url = None
        messages[row["id"]] = SourceMessage(
            row["id"], row["source"], row["channel_or_repo"], row["author"], timestamp, row["text"], url
        )
    return messages


def load_messages(graph: GraphReader, source_ids: Iterable[Any]) -> dict[str, SourceMessage]:
    query = messages_query(source_ids)
    return messages_from_rows(graph.run(query)) if query else {}
