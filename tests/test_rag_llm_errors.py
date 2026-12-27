"""LLM client errors reach the API as 503 with a safe reason, never as a bare 500.

The OpenAI and Ollama clients are real; only the HTTP reply is scripted, so no
key, Ollama or network is needed.
"""

from __future__ import annotations

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from rag.api import build_router
from rag.chain import ChatSession, TemporalQAChain
from rag.communities import CommunityIndex
from rag.llm_errors import llm_error_reason
from rag.sessions import SessionStore

openai = pytest.importorskip("openai")
ollama = pytest.importorskip("ollama")
langchain_openai = pytest.importorskip("langchain_openai")

KEY_FRAGMENT = "sk-abc123"
REQUEST = httpx.Request("POST", "http://llm.test/v1/chat/completions")


class EmptyGraph:
    def run(self, query):
        return []


def openai_model(status: int, code: str | None = None):
    """The real ChatOpenAI, talking to a server that always replies with this error."""
    body = {"error": {"message": f"Problem with key {KEY_FRAGMENT}", "type": code, "code": code}}
    transport = httpx.MockTransport(lambda request: httpx.Response(status, json=body))
    return langchain_openai.ChatOpenAI(
        model="gpt-4o",
        api_key="test",
        base_url="http://llm.test/v1",
        max_retries=0,
        http_client=httpx.Client(transport=transport),
    )


def client_for(llm, communities=None) -> TestClient:
    chain = TemporalQAChain(llm, EmptyGraph())
    app = FastAPI()
    app.include_router(build_router(SessionStore(lambda: ChatSession(chain)), communities))
    # Unhandled errors become a 500 reply, as they do on a real server.
    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize(
    ("status", "code", "reason"),
    [
        (429, "insufficient_quota", "no credits left"),
        (429, "rate_limit_exceeded", "rate limited"),
        (401, "invalid_api_key", "rejected the API key"),
        (403, None, "rejected the API key"),
        (404, "model_not_found", "was not found"),
        (400, None, "refused the request (HTTP 400)"),
        (500, None, "service failed (HTTP 500)"),
    ],
)
def test_ask_returns_503_with_reason_for_openai_errors(status, code, reason) -> None:
    response = client_for(openai_model(status, code)).post(
        "/ask", json={"question": "Who argued against AWS?"}
    )
    assert response.status_code == 503
    assert reason in response.json()["detail"]
    assert KEY_FRAGMENT not in response.text


def test_communities_returns_503_without_provider_text() -> None:
    llm = openai_model(401, "invalid_api_key")

    def build() -> CommunityIndex:
        llm.invoke("summarize")
        raise AssertionError("the model call should have failed")

    response = client_for(llm, build).get("/communities")
    assert response.status_code == 503
    assert "rejected the API key" in response.json()["detail"]
    assert KEY_FRAGMENT not in response.text


def test_openai_connection_errors() -> None:
    for exc in (openai.APIConnectionError(request=REQUEST), openai.APITimeoutError(REQUEST)):
        assert llm_error_reason(exc) == "The language model could not be reached"


def test_ollama_model_not_pulled() -> None:
    exc = ollama.ResponseError("model 'llama3' not found", 404)
    assert llm_error_reason(exc) == "The configured language model was not found"


def test_other_errors_are_not_llm_errors() -> None:
    assert llm_error_reason(ValueError("bug in our code")) is None
    assert llm_error_reason(ConnectionError("refused")) is None


def test_bugs_in_our_code_are_still_500() -> None:
    class BrokenGraph:
        def run(self, query):
            raise KeyError("bug")

    def build() -> SessionStore:
        from langchain_core.language_models.fake_chat_models import FakeListChatModel

        cypher = "MATCH (p:Person)-[r:ARGUED_AGAINST]->(t:Technology) RETURN p.name AS fact LIMIT 5"
        chain = TemporalQAChain(FakeListChatModel(responses=[cypher]), BrokenGraph())
        return SessionStore(lambda: ChatSession(chain))

    app = FastAPI()
    app.include_router(build_router(build))
    client = TestClient(app, raise_server_exceptions=False)
    assert client.post("/ask", json={"question": "Who argued against AWS?"}).status_code == 500
