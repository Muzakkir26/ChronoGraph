import pytest
from pydantic import ValidationError

from api.schemas import (
    CitationItem,
    GraphEdge,
    GraphNode,
    GraphViewResponse,
    IngestResponse,
    QueryRequest,
    QueryResponse,
    SourceLookupResponse,
    TimelineEntryItem,
)


def test_query_request_and_response_schemas():
    req = QueryRequest(
        question="Why did we switch from AWS to GCP in 2023?",
        history=[{"role": "user", "content": "Tell me about cloud costs"}],
        start_date="2023-01-01T00:00:00Z",
        end_date="2023-12-31T23:59:59Z",
    )
    assert req.question.startswith("Why did we switch")
    assert len(req.history) == 1

    resp = QueryResponse(
        answer="Engineering migrated from AWS to GCP due to 42% higher RDS and NAT egress costs.",
        timeline=[
            TimelineEntryItem(
                date="Jan 2023",
                summary="Ananya flagged a 42% AWS RDS and NAT egress spike.",
                citationId="slack-infra-2023-01-18-001",
            )
        ],
        citations=[
            CitationItem(
                id="slack-infra-2023-01-18-001",
                source="slack",
                label="Slack #infrastructure, 18 Jan",
                timestamp="2023-01-18T09:15:00Z",
                author="ananya",
                channelOrRepo="#infrastructure",
                excerpt="Our AWS RDS and NAT Gateway egress bill jumped 42% this month.",
            )
        ],
        subgraph=GraphViewResponse(
            nodes=[
                GraphNode(id="ananya", label="Ananya", type="Person"),
                GraphNode(id="aws", label="AWS", type="Technology"),
            ],
            edges=[
                GraphEdge(
                    id="edge-1",
                    source="ananya",
                    target="aws",
                    relation="ARGUED_AGAINST",
                    timestamp="2023-01-18T09:15:00Z",
                    source_id="slack-infra-2023-01-18-001",
                )
            ],
        ),
    )
    assert resp.success is True
    assert len(resp.citations) == 1
    assert len(resp.subgraph.edges) == 1


def test_query_request_rejects_blank_question():
    with pytest.raises(ValidationError):
        QueryRequest(question="")


def test_source_lookup_and_ingest_schemas():
    lookup = SourceLookupResponse(
        message={
            "id": "slack-infra-2023-01-18-001",
            "source": "slack",
            "channel_or_repo": "#infrastructure",
            "author": "ananya",
            "timestamp": "2023-01-18T09:15:00Z",
            "text": "Our AWS RDS bill jumped 42%.",
        },
        triples=[],
    )
    assert lookup.message.source == "slack"

    ingest = IngestResponse(
        processed_messages=51,
        verified_triples=315,
        rejected_triples=0,
        extraction_mode="fallback",
    )
    assert ingest.verified_triples == 315
