"""HTTP routes for the RAG engine: POST /ask and DELETE /conversations/{id}.

The FastAPI app mounts them with:

    from rag.api import build_router, default_store
    app.include_router(build_router(default_store))

Pass the factory itself (not its result) and the store is built on the first
request, so the app starts and /health answers even when Neo4j or the LLM is
not set up. Tests pass their own store.
"""

from __future__ import annotations

from datetime import datetime
from functools import lru_cache
from typing import Callable, Optional, Union

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from rag.chain import ChatSession, QAResult, TemporalQAChain
from rag.sessions import InvalidConversationId, SessionStore
from rag.timeline import TimelineFact

MAX_QUESTION_CHARS = 1000


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS)
    conversation_id: Optional[str] = Field(
        default=None,
        description="Leave empty to start a new conversation; send the returned id for follow-ups.",
    )


class TimelineItem(BaseModel):
    date: str
    timestamp: Optional[datetime]
    fact: str
    source_id: Optional[str]
    text: Optional[str]


class AskResponse(BaseModel):
    conversation_id: str
    question: str
    standalone_question: Optional[str]
    answer: str
    citations: list[str]
    timeline: list[TimelineItem]
    cypher: Optional[str]
    error: Optional[str]


def _timeline_item(fact: TimelineFact) -> TimelineItem:
    return TimelineItem(
        date=fact.date,
        timestamp=fact.timestamp,
        fact=fact.fact,
        source_id=fact.source_id,
        text=fact.text,
    )


def to_response(conversation_id: str, result: QAResult) -> AskResponse:
    return AskResponse(
        conversation_id=conversation_id,
        question=result.question,
        standalone_question=result.standalone_question,
        answer=result.answer,
        citations=list(result.citations),
        timeline=[_timeline_item(f) for f in result.timeline],
        cypher=result.cypher,
        error=result.error,
    )


def _backend_errors() -> tuple[type[BaseException], ...]:
    """Connection errors from Neo4j or the LLM client, mapped to 503 instead of 500."""
    errors: list[type[BaseException]] = [ConnectionError, TimeoutError]
    try:
        from neo4j.exceptions import ServiceUnavailable, AuthError

        errors += [ServiceUnavailable, AuthError]
    except ImportError:
        pass
    try:
        import httpx

        errors.append(httpx.TransportError)
    except ImportError:
        pass
    return tuple(errors)


_BACKEND_ERRORS = _backend_errors()


StoreSource = Union[SessionStore, Callable[[], SessionStore]]


class EngineUnavailable(RuntimeError):
    """The LLM or Neo4j could not be reached or set up."""


def _store_getter(source: StoreSource) -> Callable[[], SessionStore]:
    if isinstance(source, SessionStore):
        return lambda: source

    def get() -> SessionStore:
        try:
            return source()
        except Exception as exc:  # missing package, bad provider, bad settings
            raise EngineUnavailable(f"RAG engine is not available: {exc}") from exc

    return get


def build_router(store: StoreSource) -> APIRouter:
    """Routes over a ready store, or over a factory called on first use."""
    router = APIRouter(tags=["rag"])
    get_store = _store_getter(store)

    # Plain `def` handlers: FastAPI runs them in a worker thread, so the
    # blocking LLM and Neo4j calls do not stall the event loop.
    @router.post("/ask", response_model=AskResponse)
    def ask(request: AskRequest) -> AskResponse:
        question = request.question.strip()
        if not question:
            raise HTTPException(status_code=422, detail="question must not be blank")
        try:
            conversation_id, result = get_store().ask(question, request.conversation_id)
        except InvalidConversationId as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except EngineUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except _BACKEND_ERRORS as exc:
            raise HTTPException(
                status_code=503,
                detail=f"RAG backend unreachable ({type(exc).__name__})",
            ) from exc
        return to_response(conversation_id, result)

    @router.delete("/conversations/{conversation_id}", status_code=204)
    def reset(conversation_id: str) -> Response:
        try:
            store_ = get_store()
        except EngineUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        if not store_.reset(conversation_id):
            raise HTTPException(status_code=404, detail="conversation not found")
        return Response(status_code=204)

    return router


@lru_cache(maxsize=1)
def default_store() -> SessionStore:
    """One store backed by the real LLM and Neo4j, built from environment settings."""
    from rag.config import RagSettings
    from rag.graph_client import Neo4jReader
    from rag.llm import build_chat_model

    settings = RagSettings.from_env()
    chain = TemporalQAChain(build_chat_model(settings), Neo4jReader(settings), settings.max_rows)
    return SessionStore(lambda: ChatSession(chain))
