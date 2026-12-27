from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes.query_route import router as query_router

app = FastAPI()
app.include_router(query_router)
client = TestClient(app)


def test_post_api_query_returns_chronological_citations_and_subgraph():
    response = client.post(
        "/api/query",
        json={"question": "Why did we switch from AWS to GCP in 2023?"},
    )
    assert response.status_code == 200
    body = response.json()

    assert body["success"] is True
    assert len(body["timeline"]) >= 3
    assert len(body["citations"]) >= 3
    assert len(body["subgraph"]["nodes"]) >= 3
    assert len(body["subgraph"]["edges"]) >= 3

    timestamps = [c["timestamp"] for c in body["citations"]]
    assert timestamps == sorted(timestamps), "Citations must be returned in chronological order"


def test_post_api_query_filters_by_date_range():
    response = client.post(
        "/api/query",
        json={
            "question": "AWS GCP migration",
            "start_date": "2023-03-01T00:00:00Z",
            "end_date": "2023-04-30T23:59:59Z",
        },
    )
    assert response.status_code == 200
    body = response.json()
    for citation in body["citations"]:
        assert "2023-03-" in citation["timestamp"] or "2023-04-" in citation["timestamp"]


def test_post_api_query_handles_no_matches_and_blank_input():
    no_match = client.post("/api/query", json={"question": "quantum blockchain unicorn"})
    assert no_match.status_code == 200
    assert no_match.json()["citations"] == []

    blank = client.post("/api/query", json={"question": ""})
    assert blank.status_code == 422
