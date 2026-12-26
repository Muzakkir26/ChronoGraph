"""The part of the graph behind an answer, for the graph view.

The rows an answer is built from only hold a sentence and a source id, because the
LLM writes that query. So the nodes and edges are read again with a fixed query:
every claim (ADVOCATED_FOR, ARGUED_AGAINST, AFFECTS, MADE, SUPERSEDES) made in the
messages the answer cites, or in the whole timeline when it cites none.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Iterable, Mapping, Optional

from rag.communities import edges_query
from rag.cypher_guard import validate_cypher
from rag.graph_client import GraphReader
from rag.timeline import TimelineFact, to_datetime

MAX_SUBGRAPH_EDGES = 300

# Source ids come from rows of an LLM-written query, so check them before quoting them in Cypher.
_SOURCE_ID = re.compile(r"[A-Za-z0-9._-]+")


@dataclass(frozen=True)
class SubgraphNode:
    id: str
    label: str
    type: str


@dataclass(frozen=True)
class SubgraphEdge:
    id: str
    source: str
    target: str
    relation: str
    timestamp: datetime
    source_id: str
    action: Optional[str] = None


@dataclass
class Subgraph:
    nodes: list[SubgraphNode] = field(default_factory=list)
    edges: list[SubgraphEdge] = field(default_factory=list)


def subgraph_query(source_ids: Iterable[str]) -> Optional[str]:
    """Query for the claims made in these messages, or None if no id is usable."""
    ids = [s for s in dict.fromkeys(source_ids) if isinstance(s, str) and _SOURCE_ID.fullmatch(s)]
    if not ids:
        return None
    id_list = ", ".join(f"'{s}'" for s in ids)
    query = edges_query(MAX_SUBGRAPH_EDGES, where=f"r.source_id IN [{id_list}]")
    return validate_cypher(query, max_rows=MAX_SUBGRAPH_EDGES)


def subgraph_from_rows(rows: Iterable[Mapping[str, Any]]) -> Subgraph:
    """Unique nodes and edges in time order. Undated or incomplete rows are skipped."""
    nodes: dict[tuple[str, str], SubgraphNode] = {}
    used_ids: set[str] = set()
    edges: dict[str, SubgraphEdge] = {}

    def node_id(row: Mapping[str, Any], end: str) -> str:
        key = (str(row[f"{end}_label"]), str(row[f"{end}_id"]))
        if key not in nodes:
            label, raw_id = key
            # Ids are unique per label only: a person and a technology may share one.
            unique = raw_id if raw_id not in used_ids else f"{label}:{raw_id}"
            used_ids.add(unique)
            nodes[key] = SubgraphNode(unique, str(row.get(f"{end}_name") or raw_id), label)
        return nodes[key].id

    required = ("start_id", "start_label", "end_id", "end_label", "relation", "source_id")
    for row in rows:
        timestamp = to_datetime(row.get("timestamp"))
        if timestamp is None or any(not row.get(name) for name in required):
            continue
        start, end = node_id(row, "start"), node_id(row, "end")
        edge_id = f"{row['source_id']}:{start}:{row['relation']}:{end}"
        edges.setdefault(
            edge_id,
            SubgraphEdge(
                edge_id, start, end, row["relation"], timestamp, row["source_id"], row.get("action")
            ),
        )
    return Subgraph(list(nodes.values()), sorted(edges.values(), key=lambda e: e.timestamp))


def load_subgraph(
    graph: GraphReader, citations: Iterable[str], timeline: Iterable[TimelineFact]
) -> Subgraph:
    """Nodes and edges behind an answer: from its cited messages, else from its timeline."""
    source_ids = list(citations) or [f.source_id for f in timeline if f.source_id]
    query = subgraph_query(source_ids)
    return subgraph_from_rows(graph.run(query)) if query else Subgraph()
