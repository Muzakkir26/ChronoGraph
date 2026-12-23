import json

import httpx

from extraction.llm_client import OllamaClient
from extraction.triple_extractor import extract_triples_for_message
from graph.models import ExtractionRecord


SAMPLE_MESSAGE = {
    "id": "slack-arch-2023-02-22-006",
    "source": "slack",
    "channel_or_repo": "#architecture",
    "author": "rohan",
    "timestamp": "2023-02-22T16:00:00Z",
    "text": "Team approved replacing Memcached with Redis for distributed session caching and rate limiting.",
}


def test_extract_triples_uses_offline_fallback_and_matches_contract():
    def offline_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Offline", request=request)

    with httpx.Client(transport=httpx.MockTransport(offline_handler)) as http_client:
        client = OllamaClient(http_client=http_client)
        result = extract_triples_for_message(SAMPLE_MESSAGE, llm_client=client)

    assert result["extraction_mode"] == "fallback"
    validated = ExtractionRecord.model_validate({"message": result["message"], "triples": result["triples"]})
    relations = {t.relation for t in validated.triples}
    assert "AUTHORED" in relations
    assert "MADE" in relations
    assert "AFFECTS" in relations

    affects_actions = {t.object.id: t.action for t in validated.triples if t.relation == "AFFECTS"}
    assert affects_actions["memcached"] == "replaced"
    assert affects_actions["redis"] == "adopted"


def test_extract_triples_uses_ollama_when_available():
    llm_payload = {
        "message": {
            "content": json.dumps({
                "triples": [
                    {
                        "subject": {"label": "Person", "id": "rohan", "name": "Rohan"},
                        "relation": "ADVOCATED_FOR",
                        "object": {"label": "Technology", "id": "redis", "name": "Redis"},
                        "timestamp": "2023-02-22T16:00:00Z",
                        "source_id": "slack-arch-2023-02-22-006",
                    }
                ]
            })
        }
    }

    def online_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "llama3"}]})
        if request.url.path == "/api/chat":
            return httpx.Response(200, json=llm_payload)
        return httpx.Response(404)

    with httpx.Client(transport=httpx.MockTransport(online_handler)) as http_client:
        client = OllamaClient(http_client=http_client)
        result = extract_triples_for_message(SAMPLE_MESSAGE, llm_client=client)

    assert result["extraction_mode"] == "ollama"
    assert len(result["triples"]) == 1
    assert result["triples"][0]["relation"] == "ADVOCATED_FOR"
