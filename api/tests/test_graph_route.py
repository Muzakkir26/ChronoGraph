from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes.graph_route import router as graph_router

app = FastAPI()
app.include_router(graph_router)
client = TestClient(app)


def test_get_api_graph_returns_chronological_nodes_and_edges():
    response = client.get("/api/graph")
    assert response.status_code == 200
    body = response.json()

    assert len(body["nodes"]) >= 10
    assert len(body["edges"]) >= 50
    timestamps = [edge["timestamp"] for edge in body["edges"]]
    assert timestamps == sorted(timestamps)


def test_get_api_graph_filters_by_entity_and_date():
    response = client.get(
        "/api/graph",
        params={
            "entity": "aws",
            "start_date": "2023-01-01T00:00:00Z",
            "end_date": "2023-04-30T23:59:59Z",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["edges"]) >= 1
    for edge in body["edges"]:
        assert "2023-01-" in edge["timestamp"] or "2023-02-" in edge["timestamp"] or "2023-03-" in edge["timestamp"] or "2023-04-" in edge["timestamp"]


def test_get_api_source_by_id_returns_original_record_or_404():
    found = client.get("/api/sources/slack-infra-2023-01-18-001")
    assert found.status_code == 200
    body = found.json()
    assert body["success"] is True
    assert body["message"]["source"] == "slack"
    assert "42%" in body["message"]["text"]
    assert len(body["triples"]) >= 1

    missing = client.get("/api/sources/does-not-exist-999")
    assert missing.status_code == 404
