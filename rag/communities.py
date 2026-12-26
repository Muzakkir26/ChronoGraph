"""Community summarization: group the graph into topics and summarize each one.

Questions such as "Give me an overview of the infrastructure history" are too
broad for a single Cypher query. Instead the graph is split into communities
(people, technologies and decisions that keep appearing together), and each
community gets a short, dated, cited summary written once by the LLM.

1. ``load_edges``: one fixed read-only query returns every dated claim
   (ADVOCATED_FOR, ARGUED_AGAINST, AFFECTS, MADE, SUPERSEDES) with its source.
2. ``detect_communities``: connected components of the entity graph; a
   component larger than ``MAX_COMMUNITY_SIZE`` nodes is split further with
   weighted label propagation. Both steps are deterministic (sorted order,
   ties go to the smallest label), so the same graph gives the same communities.
   Every node is in exactly one community; a fact linking two communities is
   kept in both, so neither summary loses it.
3. ``CommunitySummarizer``: the LLM summarizes each community's timeline;
   made-up citations are removed, as for normal answers.
4. ``CommunityIndex``: holds the summaries and picks the ones that match a
   question, so the chain can answer overview questions from them.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser

from rag.citations import clean_answer
from rag.cypher_guard import validate_cypher
from rag.fallback import FALLBACK_RELATIONS, search_terms
from rag.graph_client import GraphReader
from rag.prompts import community_prompt
from rag.timeline import TimelineFact, build_timeline, format_timeline

MAX_EDGES = 2000
MAX_ITERATIONS = 20
MAX_COMMUNITY_SIZE = 12
MIN_COMMUNITY_FACTS = 2
MAX_TITLE_MEMBERS = 3

_CITATION = re.compile(r"\[([A-Za-z0-9._-]+)\]")


def edges_query(limit: int, where: str = "") -> str:
    """Every dated claim with both of its ends, optionally narrowed by a condition on a, r or b."""
    condition = f"WHERE {where}\n" if where else ""
    return (
        f"MATCH (a)-[r:{'|'.join(FALLBACK_RELATIONS)}]->(b)\n"
        f"{condition}"
        "OPTIONAL MATCH (m:Message {id: r.source_id})\n"
        "RETURN a.id AS start_id, labels(a)[0] AS start_label, "
        "coalesce(a.name, a.summary, a.id) AS start_name, "
        "type(r) AS relation, r.action AS action, "
        "b.id AS end_id, labels(b)[0] AS end_label, coalesce(b.name, b.summary, b.id) AS end_name, "
        "r.timestamp AS timestamp, r.source_id AS source_id, m.text AS text\n"
        f"ORDER BY timestamp LIMIT {limit}"
    )


EDGES_QUERY = edges_query(MAX_EDGES)

# Phrases that ask for the big picture rather than one fact.
_OVERVIEW = re.compile(
    r"\b(overview|summar(y|ise|ize)|big picture|main (themes|topics|changes)|"
    r"key (themes|topics|changes|decisions)|what happened|history of|recap|tl;?dr)\b",
    re.IGNORECASE,
)


def looks_like_overview(question: str) -> bool:
    """True for broad questions that community summaries answer better than one query."""
    return bool(_OVERVIEW.search(question))


@dataclass(frozen=True)
class Edge:
    start: str  # node key, "Label:id"
    end: str
    fact: TimelineFact


@dataclass(frozen=True)
class Member:
    key: str
    label: str
    name: str
    degree: int


@dataclass
class Community:
    id: str
    members: list[Member]
    facts: list[TimelineFact]

    @property
    def title(self) -> str:
        """Technologies first (the topic), then people; decisions only if nothing else."""
        rank = {"Technology": 0, "Person": 1}
        named = sorted(
            (m for m in self.members if m.label in rank), key=lambda m: rank[m.label]
        )  # stable: keeps the degree order within each label
        top = [m.name for m in named][:MAX_TITLE_MEMBERS]
        return ", ".join(top or [m.name for m in self.members[:MAX_TITLE_MEMBERS]])

    @property
    def start_date(self) -> str:
        dated = [f for f in self.facts if f.timestamp]
        return dated[0].date if dated else "undated"

    @property
    def end_date(self) -> str:
        dated = [f for f in self.facts if f.timestamp]
        return dated[-1].date if dated else "undated"

    @property
    def source_ids(self) -> list[str]:
        seen: list[str] = []
        for fact in self.facts:
            if fact.source_id and fact.source_id not in seen:
                seen.append(fact.source_id)
        return seen

    def search_keys(self) -> set[str]:
        keys: set[str] = set()
        for member in self.members:
            keys.add(member.key.split(":", 1)[1].lower())
            keys.add(member.name.lower())
        return keys


@dataclass
class CommunitySummary:
    community: Community
    summary: str
    citations: list[str] = field(default_factory=list)

    @property
    def id(self) -> str:
        return self.community.id


def _key(label: Any, node_id: Any) -> str:
    return f"{label or 'Node'}:{node_id}"


def _fact_text(row: Mapping[str, Any]) -> str:
    relation = str(row.get("relation") or "").replace("_", " ").lower()
    action = f" ({row['action']})" if row.get("action") else ""
    return f"{row.get('start_name')} {relation} {row.get('end_name')}{action}"


def edges_from_rows(rows: Iterable[Mapping[str, Any]]) -> tuple[list[Edge], dict[str, tuple[str, str]]]:
    """Edges with a dated fact each, and node key -> (label, display name)."""
    nodes: dict[str, tuple[str, str]] = {}
    edges: list[Edge] = []
    for row in rows:
        if row.get("start_id") is None or row.get("end_id") is None:
            continue
        start = _key(row.get("start_label"), row["start_id"])
        end = _key(row.get("end_label"), row["end_id"])
        nodes.setdefault(start, (str(row.get("start_label")), str(row.get("start_name") or row["start_id"])))
        nodes.setdefault(end, (str(row.get("end_label")), str(row.get("end_name") or row["end_id"])))
        fact_row = {
            "fact": _fact_text(row),
            "timestamp": row.get("timestamp"),
            "source_id": row.get("source_id"),
            "text": row.get("text"),
        }
        for fact in build_timeline([fact_row]):
            edges.append(Edge(start, end, fact))
    return edges, nodes


def _weights(edges: list[Edge]) -> dict[str, Counter]:
    weights: dict[str, Counter] = defaultdict(Counter)
    for edge in edges:
        if edge.start == edge.end:
            continue
        weights[edge.start][edge.end] += 1
        weights[edge.end][edge.start] += 1
    return weights


def connected_components(edges: list[Edge]) -> dict[str, str]:
    """Node key -> smallest node key in its component (self-loops count as nodes)."""
    parent: dict[str, str] = {}

    def find(node: str) -> str:
        parent.setdefault(node, node)
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for edge in edges:
        a, b = find(edge.start), find(edge.end)
        if a != b:
            parent[max(a, b)] = min(a, b)
    return {node: find(node) for node in sorted(parent)}


def label_propagation(edges: list[Edge], max_iterations: int = MAX_ITERATIONS) -> dict[str, str]:
    """Node key -> community label. Edges count once per fact, so repeated links weigh more."""
    weights = _weights(edges)

    labels = {node: node for node in weights}
    order = sorted(weights)
    for _ in range(max_iterations):
        changed = False
        for node in order:
            votes: Counter = Counter()
            for neighbour, weight in weights[node].items():
                votes[labels[neighbour]] += weight
            best = max(votes.values())
            choice = min(label for label, count in votes.items() if count == best)
            # Keep the current label on a tie with it, so labels settle instead of flipping.
            if votes.get(labels[node]) == best:
                choice = labels[node]
            if choice != labels[node]:
                labels[node] = choice
                changed = True
        if not changed:
            break
    return labels


def assign_communities(edges: list[Edge], max_size: int = MAX_COMMUNITY_SIZE) -> dict[str, str]:
    """Node key -> community label: components, with large ones split by label propagation."""
    components = connected_components(edges)
    members: dict[str, list[str]] = defaultdict(list)
    for node, root in components.items():
        members[root].append(node)

    labels: dict[str, str] = {}
    for root, nodes in members.items():
        if len(nodes) <= max_size:
            labels.update({node: root for node in nodes})
            continue
        inside = set(nodes)
        split = label_propagation([e for e in edges if e.start in inside])
        labels.update({node: split.get(node, node) for node in nodes})
    return labels


def detect_communities(
    rows: Iterable[Mapping[str, Any]],
    min_facts: int = MIN_COMMUNITY_FACTS,
    max_size: int = MAX_COMMUNITY_SIZE,
) -> list[Community]:
    """Communities with at least `min_facts` facts, largest first."""
    edges, nodes = edges_from_rows(rows)
    labels = assign_communities(edges, max_size)

    groups: dict[str, list[Edge]] = defaultdict(list)
    for edge in edges:
        for label in {labels[edge.start], labels[edge.end]}:
            groups[label].append(edge)

    built: list[tuple[list[Member], list[TimelineFact]]] = []
    for label in sorted(groups):
        group = groups[label]
        degree: Counter = Counter()
        for edge in group:
            for node in {edge.start, edge.end}:
                if labels[node] == label:
                    degree[node] += 1
        facts = build_timeline(
            {"fact": e.fact.fact, "timestamp": e.fact.timestamp, "source_id": e.fact.source_id,
             "text": e.fact.text}
            for e in group
        )
        if len(facts) < min_facts:
            continue
        members = [
            Member(key, nodes[key][0], nodes[key][1], count)
            for key, count in sorted(degree.items(), key=lambda kv: (-kv[1], nodes[kv[0]][1].lower()))
        ]
        built.append((members, facts))

    built.sort(key=lambda mf: (-len(mf[1]), mf[1][0].date, mf[0][0].name.lower()))
    return [Community(f"community-{i}", members, facts) for i, (members, facts) in enumerate(built, 1)]


def load_edges(graph: GraphReader) -> list[dict[str, Any]]:
    return graph.run(validate_cypher(EDGES_QUERY, max_rows=MAX_EDGES))


def summary_citations(summary: str, community: Community) -> list[str]:
    known = set(community.source_ids)
    cited: list[str] = []
    for source_id in _CITATION.findall(summary):
        if source_id in known and source_id not in cited:
            cited.append(source_id)
    return cited


class CommunitySummarizer:
    def __init__(self, llm: BaseChatModel) -> None:
        self._chain = community_prompt() | llm | StrOutputParser()

    def summarize(self, community: Community) -> CommunitySummary:
        members = ", ".join(f"{m.name} ({m.label})" for m in community.members)
        raw = self._chain.invoke(
            {
                "members": members,
                "period": f"{community.start_date} to {community.end_date}",
                "timeline": format_timeline(community.facts),
            }
        )
        summary = clean_answer(raw, community.facts)
        return CommunitySummary(community, summary, summary_citations(summary, community))


class CommunityIndex:
    """Community summaries for the whole graph, and lookup by question."""

    def __init__(self, summaries: list[CommunitySummary]) -> None:
        self.summaries = summaries

    @classmethod
    def build(
        cls, graph: GraphReader, llm: BaseChatModel, min_facts: int = MIN_COMMUNITY_FACTS
    ) -> "CommunityIndex":
        summarizer = CommunitySummarizer(llm)
        communities = detect_communities(load_edges(graph), min_facts=min_facts)
        return cls([summarizer.summarize(c) for c in communities])

    def __len__(self) -> int:
        return len(self.summaries)

    def get(self, community_id: str) -> Optional[CommunitySummary]:
        return next((s for s in self.summaries if s.id == community_id), None)

    def relevant(self, question: str, limit: int = 3) -> list[CommunitySummary]:
        """Summaries whose members the question names, best match first.

        A question that names nothing in the graph ("Give me an overview")
        gets the largest communities.
        """
        terms = set(search_terms(question))
        scored = [(len(terms & s.community.search_keys()), i, s) for i, s in enumerate(self.summaries)]
        matched = [item for item in scored if item[0] > 0]
        if matched:
            matched.sort(key=lambda item: (-item[0], item[1]))
            return [s for _, _, s in matched[:limit]]
        return self.summaries[:limit]


def community_context(summaries: list[CommunitySummary]) -> tuple[str, list[TimelineFact]]:
    """Summaries as prompt text, and the facts behind them for citation checks."""
    blocks: list[str] = []
    facts: list[TimelineFact] = []
    for s in summaries:
        c = s.community
        blocks.append(f"Topic: {c.title} ({c.start_date} to {c.end_date})\n{s.summary}")
        facts.extend(c.facts)
    return "\n\n".join(blocks), facts
