"""The nodes and edges sent with an answer for the graph view.

The live test at the bottom needs Neo4j (RUN_NEO4J_TESTS=1).
"""

from __future__ import annotations

import os

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from rag.api import build_router
from rag.chain import NO_FACTS_ANSWER, ChatSession, TemporalQAChain
from rag.graph_client import QueryError
from rag.sessions import SessionStore
from rag.subgraph import subgraph_from_rows, subgraph_query

CYPHER = (
    "MATCH (p:Person)-[r:ARGUED_AGAINST]->(t:Technology {id: 'aws'}) "
    "RETURN p.name AS fact, r.timestamp AS timestamp, r.source_id AS source_id LIMIT 10"
)
FACTS = [
    {"fact": "Engineer_A argued against AWS", "timestamp": "2023-03-14T10:00:00Z", "source_id": "slack-1"},
    {"fact": "Engineer_B argued against AWS", "timestamp": "2023-04-02T10:00:00Z", "source_id": "slack-2"},
]


def edge_row(**changes) -> dict:
    return {
        "start_id": "engineer_a", "start_label": "Person", "start_name": "Engineer_A",
        "relation": "ARGUED_AGAINST", "action": None,
        "end_id": "aws", "end_label": "Technology", "end_name": "AWS",
        "timestamp": "2023-03-14T10:00:00Z", "source_id": "slack-1", "text": "AWS costs doubled",
        **changes,
    }


class FakeGraph:
    """Answers the subgraph query with edge rows and any other query with facts."""

    def __init__(self, facts=FACTS, edges=None, error: Exception | None = None) -> None:
        self.facts, self.error = facts, error
        self.edges = [edge_row()] if edges is None else edges
        self.edge_queries: list[str] = []

    def run(self, query: str):
        if "start_id" not in query:
            return self.facts
        self.edge_queries.append(query)
        if self.error:
            raise self.error
        return self.edges


def make_chain(answer: str, graph: FakeGraph, **kwargs) -> TemporalQAChain:
    llm = FakeListChatModel(responses=[CYPHER, answer])
    return TemporalQAChain(llm, graph, **{"include_subgraph": True, **kwargs})


def test_rows_become_unique_nodes_and_edges_in_time_order() -> None:
    decision = edge_row(
        start_id="move-to-gcp", start_label="Decision", start_name="Move to GCP", relation="AFFECTS",
        action="replaced", timestamp="2023-04-05T10:00:00Z", source_id="slack-3",
    )
    graph = subgraph_from_rows([decision, edge_row(), edge_row()])
    assert {(n.id, n.label, n.type) for n in graph.nodes} == {
        ("move-to-gcp", "Move to GCP", "Decision"),
        ("aws", "AWS", "Technology"),
        ("engineer_a", "Engineer_A", "Person"),
    }
    assert [(e.source, e.relation, e.target, e.action) for e in graph.edges] == [
        ("engineer_a", "ARGUED_AGAINST", "aws", None),
        ("move-to-gcp", "AFFECTS", "aws", "replaced"),
    ]
    assert len({e.id for e in graph.edges}) == 2


def test_same_id_under_two_labels_stays_two_nodes() -> None:
    graph = subgraph_from_rows([edge_row(start_id="jenkins", end_id="jenkins")])
    assert len({n.id for n in graph.nodes}) == 2
    assert graph.edges[0].source != graph.edges[0].target


def test_undated_or_incomplete_rows_leave_no_nodes_behind() -> None:
    graph = subgraph_from_rows([edge_row(timestamp=None), edge_row(end_id=None)])
    assert (graph.nodes, graph.edges) == ([], [])


def test_unsafe_source_ids_never_reach_the_query() -> None:
    query = subgraph_query(["slack-1", "x'] DETACH DELETE a //", None, "slack-1"])
    assert "r.source_id IN ['slack-1']" in query and "DELETE" not in query
    assert subgraph_query(["it's"]) is None


def test_graph_covers_only_the_cited_messages() -> None:
    graph = FakeGraph()
    result = make_chain("Cost was the reason [slack-2].", graph).ask("Who argued against AWS?")
    assert "IN ['slack-2']" in graph.edge_queries[0]
    assert [e.target for e in result.subgraph.edges] == ["aws"]


def test_without_citations_the_whole_timeline_is_used() -> None:
    graph = FakeGraph()
    make_chain("Two engineers did.", graph).ask("Who argued against AWS?")
    assert "IN ['slack-1', 'slack-2']" in graph.edge_queries[0]


def test_no_facts_or_switched_off_means_no_extra_query() -> None:
    empty = FakeGraph(facts=[])
    result = make_chain("unused", empty).ask("Who argued against AWS?")
    assert result.answer == NO_FACTS_ANSWER and empty.edge_queries == []

    off = FakeGraph()
    result = make_chain("Cost [slack-1].", off, include_subgraph=False).ask("Who argued against AWS?")
    assert off.edge_queries == [] and result.subgraph.nodes == []


def test_answer_survives_a_refused_graph_query() -> None:
    graph = FakeGraph(error=QueryError("bad query"))
    result = make_chain("Cost [slack-1].", graph).ask("Who argued against AWS?")
    assert result.answer == "Cost [slack-1]." and result.error is None
    assert result.subgraph.edges == []


def test_ask_route_returns_the_graph() -> None:
    chain = make_chain("Cost [slack-1].", FakeGraph())
    app = FastAPI()
    app.include_router(build_router(SessionStore(lambda: ChatSession(chain))))
    body = TestClient(app).post("/ask", json={"question": "Who argued against AWS?"}).json()
    assert {"id": "aws", "label": "AWS", "type": "Technology", "timestamp": None} in body["subgraph"]["nodes"]
    edge = body["subgraph"]["edges"][0]
    assert (edge["source"], edge["target"]) == ("engineer_a", "aws")
    assert (edge["timestamp"], edge["source_id"]) == ("2023-03-14T10:00:00Z", "slack-1")


# --- Live Neo4j ---------------------------------------------------------------

@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running to read the graph behind an answer.",
)
def test_live_graph_behind_the_gcp_decision() -> None:
    from rag import ingest
    from rag.config import RagSettings
    from rag.graph_client import Neo4jReader

    settings = RagSettings.from_env()
    records, _, _ = ingest.extract_records(ingest.read_messages(), use_llm=False)
    ingest.load_records(records, settings)
    reader = Neo4jReader(settings)
    try:
        cypher = (
            "MATCH (d:Decision)-[r:AFFECTS]->(t:Technology {id: 'gcp'}) RETURN d.summary AS fact, "
            "r.timestamp AS timestamp, r.source_id AS source_id ORDER BY timestamp LIMIT 50"
        )
        source_id = "slack-arch-2023-04-05-010"
        llm = FakeListChatModel(responses=[cypher, f"The move was decided in April [{source_id}]."])
        graph = TemporalQAChain(llm, reader, include_subgraph=True).ask("Why GCP?").subgraph
    finally:
        reader.close()

    ids = {n.id for n in graph.nodes}
    assert "gcp" in ids and {n.type for n in graph.nodes} >= {"Decision", "Technology"}
    assert graph.edges and {e.source_id for e in graph.edges} == {source_id}
    assert all(e.source in ids and e.target in ids for e in graph.edges)
