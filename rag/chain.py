"""The temporal QA chain: question -> Cypher -> rows -> timeline -> cited answer.

`ChatSession` adds memory on top, so follow-up questions are rewritten into
standalone ones before Cypher is generated.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser

from rag.cypher_guard import CypherValidationError, validate_cypher
from rag.graph_client import GraphReader
from rag.memory import ConversationMemory, looks_like_follow_up
from rag.prompts import answer_prompt, condense_prompt, cypher_prompt
from rag.schema import schema_text
from rag.timeline import TimelineFact, build_timeline, format_timeline

_CITATION = re.compile(r"\[([A-Za-z0-9._-]+)\]")

NO_FACTS_ANSWER = "I could not find anything in the engineering history that answers this question."


@dataclass
class QAResult:
    question: str
    cypher: Optional[str]
    answer: str
    timeline: list[TimelineFact] = field(default_factory=list)
    citations: list[str] = field(default_factory=list)
    error: Optional[str] = None
    standalone_question: Optional[str] = None


def extract_citations(answer: str, facts: list[TimelineFact]) -> list[str]:
    """Return cited source ids in order of first use, keeping only real sources."""
    known = {f.source_id for f in facts if f.source_id}
    cited: list[str] = []
    for source_id in _CITATION.findall(answer):
        if source_id in known and source_id not in cited:
            cited.append(source_id)
    return cited


class TemporalQAChain:
    def __init__(self, llm: BaseChatModel, graph: GraphReader, max_rows: int = 50) -> None:
        self.graph = graph
        self.max_rows = max_rows
        self._cypher_chain = cypher_prompt() | llm | StrOutputParser()
        self._answer_chain = answer_prompt() | llm | StrOutputParser()
        self._condense_chain = condense_prompt() | llm | StrOutputParser()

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

    def ask(self, question: str) -> QAResult:
        try:
            cypher = self.generate_cypher(question)
        except CypherValidationError as exc:
            return QAResult(question, None, NO_FACTS_ANSWER, error=f"Rejected query: {exc}")

        facts = build_timeline(self.graph.run(cypher))
        if not facts:
            return QAResult(question, cypher, NO_FACTS_ANSWER)

        answer = self._answer_chain.invoke(
            {"question": question, "timeline": format_timeline(facts)}
        )
        return QAResult(question, cypher, answer, facts, extract_citations(answer, facts))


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
