"""The temporal QA chain: question -> Cypher -> rows -> timeline -> cited answer.

Retrieval tries, in order:

1. ``generated``: the LLM writes Cypher from the question.
2. ``repaired``: if the guard rejects that query for a schema mistake, or Neo4j
   refuses it, the LLM gets the query and the error and writes it again
   (``max_repairs`` times). Unsafe queries (writes, procedures) are never repaired.
3. ``fallback``: if nothing was found, a keyword query built in code
   (rag/fallback.py) looks up the people and technologies the question names.

Broad questions ("Give me an overview of our database history") are answered
from community summaries (rag/communities.py) when an index is given; the
result's ``retrieval`` is then ``communities``. Broad questions that name a time
("What happened in June 2023?", "Summarize 2024 onwards") are answered from everything dated in that
period (rag/periods.py), with or without an index; ``retrieval`` is then ``period``.

`ChatSession` adds memory on top, so follow-up questions are rewritten into
standalone ones before Cypher is generated.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from dataclasses import dataclass, field
from typing import Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser

from rag.communities import CommunityIndex, community_context, looks_like_overview
from rag.citations import (
    AnswerSegment,
    CitedSource,
    attach_messages,
    cited_sources,
    clean_answer,
    segment_answer,
)
from rag.cypher_guard import CypherValidationError, UnsafeCypherError, clean_cypher, validate_cypher
from rag.dates import Window, windows_label
from rag.fallback import fallback_cypher
from rag.graph_client import GraphReader, QueryError
from rag.memory import ConversationMemory, looks_like_follow_up
from rag.messages import load_messages
from rag.periods import PeriodSummarizer, asked_period, facts_for, mentions_query, period_query
from rag.prompts import answer_prompt, condense_prompt, cypher_prompt, overview_prompt, repair_prompt
from rag.schema import schema_text
from rag.subgraph import Subgraph, load_subgraph
from rag.timeline import TimelineFact, build_timeline, format_timeline

_CITATION = re.compile(r"\[([A-Za-z0-9._-]+)\]")

NO_FACTS_ANSWER = "I could not find anything in the engineering history that answers this question."


@dataclass(frozen=True)
class RetrievalAttempt:
    strategy: str  # "generated", "repaired", "fallback", "communities" or "period"
    cypher: Optional[str]
    rows: int = 0
    error: Optional[str] = None


@dataclass
class Retrieval:
    cypher: Optional[str]
    facts: list[TimelineFact]
    strategy: Optional[str]
    attempts: list[RetrievalAttempt]
    error: Optional[str] = None


@dataclass
class QAResult:
    question: str
    cypher: Optional[str]
    answer: str
    timeline: list[TimelineFact] = field(default_factory=list)
    citations: list[str] = field(default_factory=list)
    error: Optional[str] = None
    standalone_question: Optional[str] = None
    retrieval: Optional[str] = None  # strategy that found the facts
    attempts: list[RetrievalAttempt] = field(default_factory=list)
    segments: list[AnswerSegment] = field(default_factory=list)
    sources: list[CitedSource] = field(default_factory=list)
    subgraph: Subgraph = field(default_factory=Subgraph)


def extract_citations(answer: str, facts: list[TimelineFact]) -> list[str]:
    """Return cited source ids in order of first use, keeping only real sources."""
    known = {f.source_id for f in facts if f.source_id}
    cited: list[str] = []
    for source_id in _CITATION.findall(answer):
        if source_id in known and source_id not in cited:
            cited.append(source_id)
    return cited


class TemporalQAChain:
    def __init__(
        self,
        llm: BaseChatModel,
        graph: GraphReader,
        max_rows: int = 50,
        max_repairs: int = 1,
        use_fallback: bool = True,
        communities: Optional[CommunityIndex] = None,
        include_subgraph: bool = False,
        include_messages: bool = False,
    ) -> None:
        if max_repairs < 0:
            raise ValueError("max_repairs must be 0 or more")
        self.llm = llm
        self.graph = graph
        self.max_rows = max_rows
        self.max_repairs = max_repairs
        self.use_fallback = use_fallback
        self.communities = communities
        self.include_subgraph = include_subgraph
        self.include_messages = include_messages
        self._cypher_chain = cypher_prompt() | llm | StrOutputParser()
        self._repair_chain = repair_prompt() | llm | StrOutputParser()
        self._answer_chain = answer_prompt() | llm | StrOutputParser()
        self._condense_chain = condense_prompt() | llm | StrOutputParser()
        self._overview_chain = overview_prompt() | llm | StrOutputParser()
        self._periods = PeriodSummarizer(llm)

    def condense(self, question: str, history: str) -> str:
        """Rewrite a follow-up as a standalone question; fall back to the original."""
        if not history.strip():
            return question
        raw = self._condense_chain.invoke({"question": question, "history": history})
        lines = [line.strip() for line in raw.strip().splitlines() if line.strip()]
        if not lines:
            return question
        rewritten = lines[0]
        if rewritten.lower().startswith("standalone question:"):
            rewritten = rewritten.split(":", 1)[1]
        rewritten = rewritten.strip().strip('"').strip()
        return rewritten or question

    def generate_cypher(self, question: str) -> str:
        raw = self._cypher_chain.invoke(
            {"question": question, "schema": schema_text(), "max_rows": self.max_rows}
        )
        return validate_cypher(raw, max_rows=self.max_rows)

    def _repair(self, question: str, query: str, error: str) -> str:
        return self._repair_chain.invoke(
            {
                "question": question,
                "schema": schema_text(),
                "max_rows": self.max_rows,
                "query": query,
                "error": error,
            }
        )

    def retrieve(self, question: str) -> Retrieval:
        """Find dated facts for the question: generated, then repaired, then fallback Cypher."""
        attempts: list[RetrievalAttempt] = []
        cypher: Optional[str] = None
        error: Optional[str] = None

        raw = self._cypher_chain.invoke(
            {"question": question, "schema": schema_text(), "max_rows": self.max_rows}
        )
        for attempt in range(self.max_repairs + 1):
            strategy = "generated" if attempt == 0 else "repaired"
            if attempt:
                raw = self._repair(question, clean_cypher(raw), error or "")
            try:
                query = validate_cypher(raw, max_rows=self.max_rows)
            except UnsafeCypherError as exc:
                # Never repaired or replaced: the question may be asking for a write.
                error = f"Rejected query: {exc}"
                attempts.append(RetrievalAttempt(strategy, None, error=error))
                return Retrieval(None, [], None, attempts, error)
            except CypherValidationError as exc:
                error = f"Rejected query: {exc}"
                attempts.append(RetrievalAttempt(strategy, None, error=error))
                continue

            try:
                rows = self.graph.run(query)
            except QueryError as exc:
                error = f"Query failed: {exc}"
                attempts.append(RetrievalAttempt(strategy, query, error=error))
                continue

            cypher, error = query, None
            facts = build_timeline(rows)
            attempts.append(RetrievalAttempt(strategy, query, rows=len(facts)))
            if facts:
                return Retrieval(query, facts, strategy, attempts)
            break  # a valid query that finds nothing is not repaired; try the fallback

        if self.use_fallback:
            found = self._fallback(question, attempts)
            if found is not None:
                return found
        return Retrieval(cypher, [], None, attempts, error)

    def _fallback(self, question: str, attempts: list[RetrievalAttempt]) -> Optional[Retrieval]:
        raw = fallback_cypher(question, self.max_rows)
        if raw is None:
            return None
        try:
            query = validate_cypher(raw, max_rows=self.max_rows)
            facts = build_timeline(self.graph.run(query))
        except (CypherValidationError, QueryError) as exc:
            attempts.append(RetrievalAttempt("fallback", None, error=str(exc)))
            return None
        attempts.append(RetrievalAttempt("fallback", query, rows=len(facts)))
        if not facts:
            return None
        return Retrieval(query, facts, "fallback", attempts)

    def answer_overview(self, question: str) -> Optional[QAResult]:
        """Answer a broad question from community summaries, or None without an index."""
        if not self.communities or not len(self.communities):
            return None
        chosen = self.communities.relevant(question)
        summaries, facts = community_context(chosen)
        raw_answer = self._overview_chain.invoke({"question": question, "summaries": summaries})
        return self._summary_result(question, raw_answer, facts, "communities")

    def answer_period(self, question: str, period: list[Window]) -> Optional[QAResult]:
        """Summarize everything dated in the period, or None if Neo4j refuses the query."""
        attempts: list[RetrievalAttempt] = []
        # Messages that only mention something hold no claim; they count when nothing else does.
        for query in (period_query(period), mentions_query(period)):
            try:
                facts = facts_for(question, self.graph.run(query))
            except QueryError:
                return None
            attempts.append(RetrievalAttempt("period", query, rows=len(facts)))
            if facts:
                break
        if not facts:
            return QAResult(
                question,
                query,
                f"I could not find anything in the engineering history for {windows_label(period)}.",
                attempts=attempts,
            )
        raw_answer = self._periods.answer(question, facts, windows_label(period))
        return self._summary_result(question, raw_answer, facts, "period", query)

    @staticmethod
    def _summary_result(
        question: str,
        raw_answer: str,
        facts: list[TimelineFact],
        strategy: str,
        cypher: Optional[str] = None,
    ) -> QAResult:
        answer = clean_answer(raw_answer, facts)
        citations = extract_citations(answer, facts)
        # Keep the timeline to what the answer used, so the UI shows its evidence.
        used = [f for f in facts if f.source_id in set(citations)] or facts
        timeline = sorted(used, key=lambda f: f.timestamp or datetime.max.replace(tzinfo=timezone.utc))
        return QAResult(
            question,
            cypher,
            answer,
            timeline,
            citations,
            retrieval=strategy,
            attempts=[RetrievalAttempt(strategy, cypher, rows=len(timeline))],
            segments=segment_answer(answer, citations),
            sources=cited_sources(answer, facts, citations),
        )

    def ask(self, question: str) -> QAResult:
        result = self._answer(question)
        if self.include_subgraph and result.timeline:
            try:
                result.subgraph = load_subgraph(self.graph, result.citations, result.timeline)
            except QueryError:
                pass  # the answer stands without its picture
        if self.include_messages and result.sources:
            try:
                messages = load_messages(self.graph, [s.source_id for s in result.sources])
            except QueryError:
                messages = {}  # keep the text the answer's own query returned
            attach_messages(result.answer, result.sources, messages)
        return result

    def _answer(self, question: str) -> QAResult:
        period = asked_period(question)
        if period:
            summary = self.answer_period(question, period)
            if summary is not None:
                return summary
        if looks_like_overview(question):
            overview = self.answer_overview(question)
            if overview is not None:
                return overview
        found = self.retrieve(question)
        if not found.facts:
            return QAResult(
                question, found.cypher, NO_FACTS_ANSWER, error=found.error, attempts=found.attempts
            )

        facts = found.facts
        raw_answer = self._answer_chain.invoke(
            {"question": question, "timeline": format_timeline(facts)}
        )
        answer = clean_answer(raw_answer, facts)
        citations = extract_citations(answer, facts)
        return QAResult(
            question,
            found.cypher,
            answer,
            facts,
            citations,
            retrieval=found.strategy,
            attempts=found.attempts,
            segments=segment_answer(answer, citations),
            sources=cited_sources(answer, facts, citations),
        )


class ChatSession:
    """One conversation: remembers recent turns and resolves follow-up questions."""

    def __init__(self, chain: TemporalQAChain, memory: Optional[ConversationMemory] = None) -> None:
        self.chain = chain
        self.memory = memory if memory is not None else ConversationMemory()

    def ask(self, question: str) -> QAResult:
        standalone = question
        if len(self.memory) and looks_like_follow_up(question):
            standalone = self.chain.condense(question, self.memory.history_text())

        result = self.chain.ask(standalone)
        result.question = question
        result.standalone_question = standalone
        # Rejected queries are not remembered, so a bad turn cannot pollute later ones.
        if result.error is None:
            self.memory.add(question, standalone, result.answer, result.citations)
        return result

    def reset(self) -> None:
        self.memory.clear()
