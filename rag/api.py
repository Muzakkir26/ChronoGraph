"""HTTP routes for the RAG engine: POST /ask, DELETE /conversations/{id} and GET /communities.

The FastAPI app mounts them with:

    from rag.api import build_router, default_communities, default_store
    app.include_router(build_router(default_store, default_communities))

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

from api.schemas import CitationItem, GraphEdge, GraphNode, GraphViewResponse
from rag.chain import ChatSession, QAResult, RetrievalAttempt, TemporalQAChain
from rag.citations import AnswerSegment, CitedSource, citation_numbers
from rag.communities import CommunityIndex, CommunitySummary
from rag.llm_errors import LLM_ERRORS, llm_error_reason
from rag.messages import SourceMessage
from rag.sessions import InvalidConversationId, SessionStore
from rag.subgraph import Subgraph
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
    citation_number: Optional[int] = Field(
        default=None, description="Number of the citation in the answer, if this fact was cited."
    )


class AnswerSegmentItem(BaseModel):
    text: str
    source_id: Optional[str] = Field(default=None, description="Set when the segment is a citation.")
    number: Optional[int] = None


class HighlightItem(BaseModel):
    start: int
    end: int


class SourceItem(BaseModel):
    number: int
    source_id: str
    date: str
    timestamp: Optional[datetime]
    text: Optional[str]
    facts: list[str]
    highlights: list[HighlightItem] = Field(
        description="Character spans of `text` that the answer relies on, for highlighting."
    )
    citation: Optional[CitationItem] = Field(
        default=None,
        description="The original message in the shape the chat's citation card takes.",
    )


class AttemptItem(BaseModel):
    strategy: str
    cypher: Optional[str]
    rows: int
    error: Optional[str]


class AskResponse(BaseModel):
    conversation_id: str
    question: str
    standalone_question: Optional[str]
    answer: str
    citations: list[str]
    timeline: list[TimelineItem]
    cypher: Optional[str]
    error: Optional[str]
    answer_segments: list[AnswerSegmentItem] = Field(default_factory=list)
    sources: list[SourceItem] = Field(default_factory=list)
    retrieval: Optional[str] = Field(
        default=None,
        description="How the facts were found: generated, repaired, fallback, communities or period.",
    )
    attempts: list[AttemptItem] = Field(default_factory=list)
    subgraph: GraphViewResponse = Field(
        default_factory=GraphViewResponse,
        description="People, technologies and decisions behind the answer, for the graph view.",
    )


class CommunityMemberItem(BaseModel):
    id: str
    label: str
    name: str
    degree: int = Field(description="Number of facts in the community that involve this member.")


class CommunityItem(BaseModel):
    id: str
    title: str
    start_date: str
    end_date: str
    fact_count: int
    members: list[CommunityMemberItem]
    summary: str
    citations: list[str]


class CommunityDetail(CommunityItem):
    timeline: list[TimelineItem]


class CommunityList(BaseModel):
    communities: list[CommunityItem]


def _community_item(summary: CommunitySummary) -> CommunityItem:
    c = summary.community
    return CommunityItem(
        id=c.id,
        title=c.title,
        start_date=c.start_date,
        end_date=c.end_date,
        fact_count=len(c.facts),
        members=[
            CommunityMemberItem(id=m.key.split(":", 1)[1], label=m.label, name=m.name, degree=m.degree)
            for m in c.members
        ],
        summary=summary.summary,
        citations=list(summary.citations),
    )


def _community_detail(summary: CommunitySummary) -> CommunityDetail:
    numbers = citation_numbers(summary.citations)
    return CommunityDetail(
        **_community_item(summary).model_dump(),
        timeline=[_timeline_item(f, numbers) for f in summary.community.facts],
    )


def _timeline_item(fact: TimelineFact, numbers: dict[str, int]) -> TimelineItem:
    return TimelineItem(
        date=fact.date,
        timestamp=fact.timestamp,
        fact=fact.fact,
        source_id=fact.source_id,
        text=fact.text,
        citation_number=numbers.get(fact.source_id) if fact.source_id else None,
    )


def _segment_item(segment: AnswerSegment) -> AnswerSegmentItem:
    return AnswerSegmentItem(text=segment.text, source_id=segment.source_id, number=segment.number)


def _iso(timestamp: datetime) -> str:
    return timestamp.isoformat().replace("+00:00", "Z")


def _citation_item(message: SourceMessage) -> CitationItem:
    return CitationItem(
        id=message.id,
        source=message.source,
        label=message.label,
        timestamp=_iso(message.timestamp),
        author=message.author,
        channelOrRepo=message.channel_or_repo,
        excerpt=message.text,
        url=message.url,
    )


def _source_item(source: CitedSource) -> SourceItem:
    return SourceItem(
        number=source.number,
        source_id=source.source_id,
        date=source.date,
        timestamp=source.timestamp,
        text=source.text,
        facts=list(source.facts),
        highlights=[HighlightItem(start=h.start, end=h.end) for h in source.highlights],
        citation=_citation_item(source.message) if source.message else None,
    )


def _attempt_item(attempt: RetrievalAttempt) -> AttemptItem:
    return AttemptItem(
        strategy=attempt.strategy, cypher=attempt.cypher, rows=attempt.rows, error=attempt.error
    )


def _subgraph_item(subgraph: Subgraph) -> GraphViewResponse:
    return GraphViewResponse(
        nodes=[GraphNode(id=n.id, label=n.label, type=n.type) for n in subgraph.nodes],
        edges=[
            GraphEdge(
                id=e.id,
                source=e.source,
                target=e.target,
                relation=e.relation,
                timestamp=_iso(e.timestamp),
                source_id=e.source_id,
                action=e.action,
            )
            for e in subgraph.edges
        ],
    )


def to_response(conversation_id: str, result: QAResult) -> AskResponse:
    numbers = citation_numbers(result.citations)
    return AskResponse(
        conversation_id=conversation_id,
        question=result.question,
        standalone_question=result.standalone_question,
        answer=result.answer,
        citations=list(result.citations),
        timeline=[_timeline_item(f, numbers) for f in result.timeline],
        cypher=result.cypher,
        error=result.error,
        answer_segments=[_segment_item(s) for s in result.segments],
        sources=[_source_item(s) for s in result.sources],
        retrieval=result.retrieval,
        attempts=[_attempt_item(a) for a in result.attempts],
        subgraph=_subgraph_item(result.subgraph),
    )


def _backend_errors() -> tuple[type[BaseException], ...]:
    """Errors from Neo4j or the LLM client, mapped to 503 instead of 500."""
    errors: list[type[BaseException]] = [ConnectionError, TimeoutError, *LLM_ERRORS]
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


def _unavailable(exc: BaseException) -> HTTPException:
    """The 503 for a backend error, with a reason the chat UI can show."""
    reason = llm_error_reason(exc) or f"RAG backend unreachable ({type(exc).__name__})"
    return HTTPException(status_code=503, detail=reason)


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


CommunitySource = Union[CommunityIndex, Callable[[], CommunityIndex]]


def _community_getter(source: Optional[CommunitySource]) -> Callable[[], CommunityIndex]:
    if source is None:
        return lambda: CommunityIndex([])
    if isinstance(source, CommunityIndex):
        return lambda: source

    def get() -> CommunityIndex:
        try:
            return source()
        except _BACKEND_ERRORS:
            raise
        except Exception as exc:
            raise EngineUnavailable(f"Community summaries are not available: {exc}") from exc

    return get


def build_router(store: StoreSource, communities: Optional[CommunitySource] = None) -> APIRouter:
    """Routes over a ready store, or over a factory called on first use.

    `communities` is an index or a factory for one; without it GET /communities is empty.
    """
    router = APIRouter(tags=["rag"])
    get_store = _store_getter(store)
    get_communities = _community_getter(communities)

    def community_index() -> CommunityIndex:
        try:
            return get_communities()
        except EngineUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except _BACKEND_ERRORS as exc:
            raise _unavailable(exc) from exc

    @router.get("/communities", response_model=CommunityList)
    def list_communities() -> CommunityList:
        return CommunityList(communities=[_community_item(s) for s in community_index().summaries])

    @router.get("/communities/{community_id}", response_model=CommunityDetail)
    def get_community(community_id: str) -> CommunityDetail:
        summary = community_index().get(community_id)
        if summary is None:
            raise HTTPException(status_code=404, detail="community not found")
        return _community_detail(summary)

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
            raise _unavailable(exc) from exc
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
def default_chain() -> TemporalQAChain:
    """One chain backed by the real LLM and Neo4j, built from environment settings."""
    from rag.config import RagSettings
    from rag.graph_client import Neo4jReader
    from rag.llm import build_chat_model

    settings = RagSettings.from_env()
    return TemporalQAChain(
        build_chat_model(settings),
        Neo4jReader(settings),
        settings.max_rows,
        include_subgraph=True,
        include_messages=True,
    )


@lru_cache(maxsize=1)
def default_store() -> SessionStore:
    chain = default_chain()
    return SessionStore(lambda: ChatSession(chain))


@lru_cache(maxsize=1)
def default_communities() -> CommunityIndex:
    """Summaries of the loaded graph, written once on first use (one LLM call per community).

    The index is also given to the shared chain, so overview questions sent to
    /ask after this are answered from the summaries.
    """
    chain = default_chain()
    index = CommunityIndex.build(chain.graph, chain.llm)
    chain.communities = index
    return index
