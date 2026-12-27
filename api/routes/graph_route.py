"""Graph visualization and citation source lookup routes (`GET /api/graph`, `GET /api/sources/{source_id}`)."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query

from api.routes.query_route import load_extracted_records
from api.schemas import GraphEdge, GraphNode, GraphViewResponse, SourceLookupResponse
from graph.models import normalize_id, parse_utc_timestamp

router = APIRouter(prefix="/api", tags=["graph-and-sources"])


def build_subgraph_from_records(
    records: list[dict[str, Any]],
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    entity: Optional[str] = None,
) -> GraphViewResponse:
    """Converts extracted records into deduplicated, chronologically sorted graph nodes and edges."""
    start_dt = parse_utc_timestamp(start_date) if start_date else None
    end_dt = parse_utc_timestamp(end_date) if end_date else None
    entity_filter = entity.strip().lower() if entity and entity.strip() else None

    nodes_by_id: dict[str, GraphNode] = {}
    edges_by_id: dict[str, GraphEdge] = {}

    for rec in records:
        for triple in rec.get("triples", []):
            ts = parse_utc_timestamp(triple["timestamp"])
            if start_dt and ts < start_dt:
                continue
            if end_dt and ts > end_dt:
                continue

            subj = triple["subject"]
            obj = triple["object"]

            if entity_filter:
                subj_text = f"{subj['id']} {subj.get('name', '')} {subj.get('summary', '')}".lower()
                obj_text = f"{obj['id']} {obj.get('name', '')} {obj.get('summary', '')}".lower()
                if entity_filter not in subj_text and entity_filter not in obj_text:
                    continue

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

    sorted_edges = sorted(edges_by_id.values(), key=lambda e: e.timestamp)
    return GraphViewResponse(nodes=list(nodes_by_id.values()), edges=sorted_edges)


@router.get("/graph", response_model=GraphViewResponse)
def get_temporal_graph(
    start_date: Optional[str] = Query(default=None, description="ISO UTC start filter"),
    end_date: Optional[str] = Query(default=None, description="ISO UTC end filter"),
    entity: Optional[str] = Query(default=None, description="Filter edges touching an entity name/id"),
) -> GraphViewResponse:
    """Returns time-ordered graph nodes and edges for React Flow / vis.js rendering."""
    records = load_extracted_records()
    return build_subgraph_from_records(records, start_date=start_date, end_date=end_date, entity=entity)


@router.get("/sources/{source_id}", response_model=SourceLookupResponse)
def get_source_by_id(source_id: str) -> SourceLookupResponse:
    """Returns the original Slack/GitHub/Jira message and extracted triples for citation inspection."""
    normalized = normalize_id(source_id)
    records = load_extracted_records()

    for rec in records:
        msg = rec.get("message", {})
        if msg.get("id") == normalized:
            return SourceLookupResponse(
                success=True,
                message=msg,
                triples=rec.get("triples", []),
            )

    raise HTTPException(status_code=404, detail=f"Source record '{source_id}' not found")
