import json

import httpx

from extraction.llm_client import OllamaClient, parse_llm_json


def test_parse_llm_json_handles_clean_and_fenced_output():
    raw_fenced = """```json
    {"triples": [{"relation": "MADE"}]}
    ```"""
    assert parse_llm_json(raw_fenced) == {"triples": [{"relation": "MADE"}]}
    assert parse_llm_json("not valid json") == {"triples": []}
    assert parse_llm_json("") == {"triples": []}


def test_ollama_client_parses_mock_chat_response():
    mock_body = {
        "message": {
            "content": json.dumps({
                "triples": [
                    {
                        "subject": {"label": "Person", "id": "rohan", "name": "Rohan"},
                        "relation": "ADVOCATED_FOR",
                        "object": {"label": "Technology", "id": "gcp", "name": "GCP"},
                        "timestamp": "2023-03-10T10:30:00Z",
                        "source_id": "slack-infra-2023-03-10-007",
                    }
                ]
            })
        }
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "llama3"}]})
        if request.url.path == "/api/chat":
            return httpx.Response(200, json=mock_body)
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as http_client:
        client = OllamaClient(base_url="http://localhost:11434", model="llama3", http_client=http_client)
        assert client.is_available() is True

        result = client.generate_triples("system prompt", "user prompt")
        assert result["success"] is True
        assert result["model"] == "llama3"
        assert len(result["triples"]) == 1
        assert result["triples"][0]["relation"] == "ADVOCATED_FOR"


def test_ollama_client_handles_offline_connection_gracefully():
    def failing_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused", request=request)

    transport = httpx.MockTransport(failing_handler)
    with httpx.Client(transport=transport) as http_client:
        client = OllamaClient(http_client=http_client)
        assert client.is_available() is False

        result = client.generate_triples("system", "user")
        assert result["success"] is False
        assert result["triples"] == []
        assert "Connection refused" in result["error"]
