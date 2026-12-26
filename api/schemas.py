"""Pydantic API request and response schemas matching frontend TypeScript and Neo4j contracts."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

from graph.models import MessageRecord, Triple


class CitationItem(BaseModel):
    """Source citation formatted for frontend citation cards."""

    id: str
    source: Literal["slack", "github", "jira"]
    label: str
    timestamp: str
    author: str
    channelOrRepo: str
    excerpt: str
    url: Optional[str] = None


class TimelineEntryItem(BaseModel):
    """Chronological timeline entry shown alongside forensic chat answers."""

    date: str
    summary: str
    citationId: Optional[str] = None


class ChatHistoryTurn(BaseModel):
    """Previous conversation turn for follow-up questions."""

    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1)


class QueryRequest(BaseModel):
    """Request body for forensic timeline Q&A."""

    question: str = Field(..., min_length=1, max_length=1000)
    history: list[ChatHistoryTurn] = Field(default_factory=list)
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class GraphNode(BaseModel):
    """Graph node formatted for React Flow / vis.js visualization."""

    id: str
    label: str
    type: Literal["Person", "Technology", "Decision", "Message"]
    timestamp: Optional[str] = None


class GraphEdge(BaseModel):
    """Timestamped relationship edge linking two graph nodes."""

    id: str
    source: str
    target: str
    relation: str
    timestamp: str
    source_id: str
    action: Optional[str] = None


class GraphViewResponse(BaseModel):
    """Subgraph response returned by /api/graph and embedded in /api/query."""

    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)


class QueryResponse(BaseModel):
    """Structured answer with chronological timeline, citations, and subgraph."""

    success: bool = True
    answer: str
    timeline: list[TimelineEntryItem] = Field(default_factory=list)
    citations: list[CitationItem] = Field(default_factory=list)
    subgraph: GraphViewResponse = Field(default_factory=GraphViewResponse)
    error: Optional[str] = None


class SourceLookupResponse(BaseModel):
    """Original raw source message and its extracted triples for citation inspection."""

    success: bool = True
    message: MessageRecord
    triples: list[Triple] = Field(default_factory=list)


class IngestRequest(BaseModel):
    """Optional custom messages submitted for live cleaning and triple extraction."""

    messages: list[MessageRecord] = Field(default_factory=list)
    use_llm: bool = True


class IngestResponse(BaseModel):
    """Summary returned after running ingestion and extraction."""

    success: bool = True
    processed_messages: int
    verified_triples: int
    rejected_triples: int
    extraction_mode: str = "fallback"
