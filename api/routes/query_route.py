"""Forensic timeline Q&A route (`POST /api/query`) over extracted temporal triples."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter

from api.schemas import (
    CitationItem,
    GraphEdge,
    GraphNode,
    GraphViewResponse,
    QueryRequest,
    QueryResponse,
    TimelineEntryItem,
)
from graph.models import parse_utc_timestamp

ROOT = Path(__file__).resolve().parents[2]
EXTRACTED_PATH = ROOT / "extraction" / "data" / "extracted_triples.json"

_STOPWORDS = {
    "why", "what", "when", "who", "how", "did", "we", "the", "a", "an", "to",
    "from", "in", "on", "of", "for", "and", "or", "is", "was", "were", "about",
    "our", "main", "concerns", "switch", "move", "change", "between", "over",
}

router = APIRouter(prefix="/api", tags=["forensic-query"])


def load_extracted_records(path: Path = EXTRACTED_PATH) -> list[dict[str, Any]]:
    """Loads verified ExtractionRecords exported by the extraction pipeline."""
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, list) else []


def _extract_keywords(question: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9.+-]{2,}", question.lower())
    return [tok for tok in tokens if tok not in _STOPWORDS]


def _format_month_year(iso_ts: str) -> str:
    dt = parse_utc_timestamp(iso_ts)
    return dt.strftime("%b %Y")


def _format_citation_label(msg: dict[str, Any]) -> str:
    dt = parse_utc_timestamp(msg["timestamp"])
    day_month = dt.strftime("%d %b").lstrip("0")
    source = msg["source"]
    if source == "slack":
        return f"Slack {msg['channel_or_repo']}, {day_month}"
    if source == "jira":
        return f"Jira {msg['channel_or_repo']}"
    return f"GitHub {msg['channel_or_repo']}"


def _in_date_range(
    iso_ts: str,
    start_dt: datetime | None,
    end_dt: datetime | None,
) -> bool:
    ts = parse_utc_timestamp(iso_ts)
    if start_dt and ts < start_dt:
        return False
    if end_dt and ts > end_dt:
        return False
    return True


def build_query_response(
    request: QueryRequest,
    records: list[dict[str, Any]],
) -> QueryResponse:
    """Scores and sorts matching historical records chronologically into a cited answer."""
    keywords = _extract_keywords(request.question)
    start_dt = parse_utc_timestamp(request.start_date) if request.start_date else None
    end_dt = parse_utc_timestamp(request.end_date) if request.end_date else None

    matched: list[tuple[int, dict[str, Any]]] = []
    for rec in records:
        msg = rec.get("message", {})
        if not msg or not _in_date_range(msg["timestamp"], start_dt, end_dt):
            continue

        haystack = f"{msg.get('text', '')} {msg.get('author', '')} {msg.get('channel_or_repo', '')}".lower()
        score = sum(1 for kw in keywords if kw in haystack)
        if score > 0:
            matched.append((score, rec))

    if not matched:
        return QueryResponse(
            success=True,
            answer="No matching engineering records were found for that query in the selected timeframe.",
        )

    # Keep highest-relevance records (up to 8), then sort strictly by timestamp ascending
    matched.sort(key=lambda pair: (-pair[0], pair[1]["message"]["timestamp"]))
    top_records = [pair[1] for pair in matched[:8]]
    top_records.sort(key=lambda r: r["message"]["timestamp"])

    timeline: list[TimelineEntryItem] = []
    citations: list[CitationItem] = []
    nodes_by_id: dict[str, GraphNode] = {}
    edges_by_id: dict[str, GraphEdge] = {}
    narrative_parts: list[str] = []

    for rec in top_records:
        msg = rec["message"]
        msg_id = msg["id"]
        month_label = _format_month_year(msg["timestamp"])

        timeline.append(
            TimelineEntryItem(
                date=month_label,
                summary=msg["text"],
                citationId=msg_id,
            )
        )
        citations.append(
            CitationItem(
                id=msg_id,
                source=msg["source"],
                label=_format_citation_label(msg),
                timestamp=msg["timestamp"],
                author=msg["author"],
                channelOrRepo=msg["channel_or_repo"],
                excerpt=msg["text"],
                url=msg.get("url"),
            )
        )
        narrative_parts.append(f"[{month_label} | {msg['author']}] {msg['text']} ({msg_id})")

        for triple in rec.get("triples", []):
            subj = triple["subject"]
            obj = triple["object"]

            if subj["id"] not in nodes_by_id:
                nodes_by_id[subj["id"]] = GraphNode(
                    id=subj["id"],
                    label=subj.get("name") or subj.get("summary") or subj["id"],
                    type=subj["label"],
                    timestamp=triple["timestamp"],
                )
            if obj["id"] not in nodes_by_id:
                nodes_by_id[obj["id"]] = GraphNode(
                    id=obj["id"],
                    label=obj.get("name") or obj.get("summary") or obj["id"],
                    type=obj["label"],
                    timestamp=triple["timestamp"],
                )

            edge_id = f"{subj['id']}-{triple['relation']}-{obj['id']}-{triple['source_id']}"
            if edge_id not in edges_by_id:
                edges_by_id[edge_id] = GraphEdge(
                    id=edge_id,
                    source=subj["id"],
                    target=obj["id"],
                    relation=triple["relation"],
                    timestamp=triple["timestamp"],
                    source_id=triple["source_id"],
                    action=triple.get("action"),
                )

    answer = (
        f"Chronological summary across {len(top_records)} historical records "
        f"({timeline[0].date} to {timeline[-1].date}): "
        + " ".join(narrative_parts[:4])
    )

    return QueryResponse(
        success=True,
        answer=answer,
        timeline=timeline,
        citations=citations,
        subgraph=GraphViewResponse(
            nodes=list(nodes_by_id.values()),
            edges=list(edges_by_id.values()),
        ),
    )


@router.post("/query", response_model=QueryResponse)
def query_chronograph(request: QueryRequest) -> QueryResponse:
    """Answers forensic timeline questions with sorted citations and graph context."""
    records = load_extracted_records()
    return build_query_response(request, records)
