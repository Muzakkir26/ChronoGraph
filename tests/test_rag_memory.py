"""Tests for follow-up memory: ConversationMemory, the follow-up check and ChatSession.

A fake chat model answers in order (condense, Cypher, answer), so no Neo4j or LLM is needed.
"""

from __future__ import annotations

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from rag.chain import ChatSession, TemporalQAChain
from rag.cli import chat_loop
from rag.memory import ConversationMemory, looks_like_follow_up

AWS_AGAINST = (
    "MATCH (p:Person)-[r:ARGUED_AGAINST]->(t:Technology {id: 'aws'}) "
    "RETURN p.name AS fact, r.timestamp AS timestamp, r.source_id AS source_id "
    "ORDER BY timestamp LIMIT 10"
)
GCP_FOR = (
    "MATCH (p:Person)-[r:ADVOCATED_FOR]->(t:Technology {id: 'gcp'}) "
    "RETURN p.name AS fact, r.timestamp AS timestamp, r.source_id AS source_id "
    "ORDER BY timestamp LIMIT 10"
)
ROWS = [{"fact": "Engineer_A raised AWS cost", "timestamp": "2023-03-14T10:00:00Z", "source_id": "slack-1042"}]


class FakeGraph:
    def __init__(self, rows):
        self.rows = rows
        self.queries: list[str] = []

    def run(self, query):
        self.queries.append(query)
        return self.rows


# --- follow-up detection ---------------------------------------------------------

@pytest.mark.parametrize(
    "question",
    [
        "And who argued against it?",
        "Why did they do that?",
        "What about Redis?",
        "Who else pushed for this?",
        "Why?",
        "When exactly?",
    ],
)
def test_detects_follow_ups(question: str) -> None:
    assert looks_like_follow_up(question)


@pytest.mark.parametrize(
    "question",
    [
        "Why did we move from AWS to GCP in 2023?",
        "Who argued against Memcached?",
        "What decisions affected Redis in 2025?",
        "",
    ],
)
def test_standalone_questions_are_not_follow_ups(question: str) -> None:
    assert not looks_like_follow_up(question)


# --- memory -----------------------------------------------------------------------

def test_memory_keeps_only_recent_turns() -> None:
    memory = ConversationMemory(max_turns=2)
    for n in range(3):
        memory.add(f"q{n}", f"standalone q{n}", f"answer {n}")
    assert [t.question for t in memory.turns] == ["q1", "q2"]
    assert "standalone q0" not in memory.history_text()
    assert "User: standalone q2" in memory.history_text()


def test_memory_shortens_long_answers_and_clears() -> None:
    memory = ConversationMemory()
    memory.add("q", "q", "word " * 200)
    assert len(memory.history_text()) < 400
    memory.clear()
    assert len(memory) == 0 and memory.history_text() == ""


def test_memory_rejects_zero_turns() -> None:
    with pytest.raises(ValueError):
        ConversationMemory(max_turns=0)


# --- condense ---------------------------------------------------------------------

def test_condense_cleans_model_output() -> None:
    llm = FakeListChatModel(responses=['Standalone question: "Who argued against AWS?"\nextra line'])
    chain = TemporalQAChain(llm, FakeGraph([]))
    assert chain.condense("Who argued against it?", "User: Why did we leave AWS?") == "Who argued against AWS?"


def test_condense_falls_back_on_empty_output_or_history() -> None:
    chain = TemporalQAChain(FakeListChatModel(responses=["   "]), FakeGraph([]))
    assert chain.condense("Who argued against it?", "User: Why did we leave AWS?") == "Who argued against it?"
    # No history: the model is never called (it would raise on an empty response list).
    assert TemporalQAChain(FakeListChatModel(responses=[]), FakeGraph([])).condense("x?", "") == "x?"


# --- chat session -----------------------------------------------------------------

def test_session_rewrites_follow_up_before_generating_cypher() -> None:
    llm = FakeListChatModel(
        responses=[
            AWS_AGAINST,                       # turn 1: Cypher (no condense, nothing to refer back to)
            "Cost came up first [slack-1042].",  # turn 1: answer
            "Who advocated for GCP in 2023?",  # turn 2: condense
            GCP_FOR,                           # turn 2: Cypher
            "Engineer_A pushed for GCP [slack-1042].",
        ]
    )
    graph = FakeGraph(ROWS)
    session = ChatSession(TemporalQAChain(llm, graph))

    first = session.ask("Who argued against AWS in 2023?")
    second = session.ask("And who pushed for the replacement?")

    assert first.standalone_question == first.question
    assert second.question == "And who pushed for the replacement?"
    assert second.standalone_question == "Who advocated for GCP in 2023?"
    assert graph.queries == [AWS_AGAINST, GCP_FOR]
    assert second.citations == ["slack-1042"]
    assert [t.standalone_question for t in session.memory.turns] == [
        "Who argued against AWS in 2023?",
        "Who advocated for GCP in 2023?",
    ]


def test_session_skips_condense_for_standalone_question() -> None:
    llm = FakeListChatModel(responses=[AWS_AGAINST, "First [slack-1042].", GCP_FOR, "Second [slack-1042]."])
    session = ChatSession(TemporalQAChain(llm, FakeGraph(ROWS)))
    session.ask("Who argued against AWS in 2023?")
    result = session.ask("Who advocated for GCP in 2023?")
    assert result.standalone_question == result.question
    assert result.answer == "Second [slack-1042]."


def test_rejected_turn_is_not_remembered_and_reset_clears() -> None:
    llm = FakeListChatModel(responses=["MATCH (n) DETACH DELETE n", AWS_AGAINST, "Answer [slack-1042]."])
    session = ChatSession(TemporalQAChain(llm, FakeGraph(ROWS)))

    bad = session.ask("Delete the AWS history")
    assert bad.error and len(session.memory) == 0

    session.ask("Who argued against AWS in 2023?")
    assert len(session.memory) == 1
    session.reset()
    assert len(session.memory) == 0


def test_chat_loop_handles_reset_and_exit(capsys) -> None:
    llm = FakeListChatModel(responses=[AWS_AGAINST, "Answer [slack-1042]."])
    session = ChatSession(TemporalQAChain(llm, FakeGraph(ROWS)))
    inputs = iter(["Who argued against AWS in 2023?", "", "reset", "exit"])

    chat_loop(session, read=lambda _prompt: next(inputs))

    out = capsys.readouterr().out
    assert "Answer [slack-1042]." in out and "Sources: slack-1042" in out
    assert "Context cleared." in out
    assert len(session.memory) == 0
