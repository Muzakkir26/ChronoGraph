"""HTTP routes for the RAG engine: POST /ask and DELETE /conversations/{id}.

The FastAPI app mounts them with:

    from rag.api import build_router, default_store
    app.include_router(build_router(default_store()))

Only `default_store()` builds the real LLM and Neo4j reader, so importing this
module needs neither. Tests pass their own store.
"""

from __future__ import annotations

from datetime import datetime
from functools import lru_cache
from typing import Optional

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


def build_router(store: SessionStore) -> APIRouter:
    router = APIRouter(tags=["rag"])

    # Plain `def` handlers: FastAPI runs them in a worker thread, so the
    # blocking LLM and Neo4j calls do not stall the event loop.
    @router.post("/ask", response_model=AskResponse)
    def ask(request: AskRequest) -> AskResponse:
        question = request.question.strip()
        if not question:
            raise HTTPException(status_code=422, detail="question must not be blank")
        try:
            conversation_id, result = store.ask(question, request.conversation_id)
        except InvalidConversationId as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return to_response(conversation_id, result)

    @router.delete("/conversations/{conversation_id}", status_code=204)
    def reset(conversation_id: str) -> Response:
        if not store.reset(conversation_id):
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
