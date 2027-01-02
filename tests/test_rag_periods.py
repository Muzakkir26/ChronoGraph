"""Period summaries: "What happened in June 2023?" answered from that month only.

The fake model answers from the prompt it gets, so the tests see what was really sent.
The live tests at the bottom need Neo4j (RUN_NEO4J_TESTS=1).
"""

from __future__ import annotations

import os
import re
from datetime import date
from threading import Lock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.language_models.chat_models import SimpleChatModel
from pydantic import PrivateAttr

from rag.api import build_router
from rag.chain import ChatSession, TemporalQAChain
from rag.communities import MAX_EDGES
from rag.cypher_guard import validate_cypher
from rag.dates import Window, date_windows, windows_label
from rag.graph_client import QueryError
from rag.periods import (
    PeriodSummarizer,
    asked_period,
    facts_for,
    mentions_query,
    period_query,
    split_by_month,
)
from rag.sessions import SessionStore

CYPHER = "MATCH (p:Person)-[r:ARGUED_AGAINST]->(t:Technology) RETURN p.name AS fact LIMIT 5"


class PromptModel(SimpleChatModel):
    """Cites every source id in its prompt; returns Cypher when asked for a query."""

    _prompts: list = PrivateAttr(default_factory=list)
    _lock: object = PrivateAttr(default_factory=Lock)

    @property
    def _llm_type(self) -> str:
        return "prompt-model"

    @property
    def prompts(self) -> list[str]:
        return self._prompts

    def _call(self, messages, stop=None, run_manager=None, **kwargs) -> str:
        with self._lock:
            self._prompts.append(messages[-1].content)
        if "Cypher" in messages[0].content:
            return CYPHER
        ids = dict.fromkeys(re.findall(r"\[([a-z]+-[\w-]*\d)\]", messages[-1].content))
        return "Summary " + " ".join(f"[{i}]" for i in ids) + " [made-up-77]."


def edge(start, relation, end, ts, source, text="", start_label="Person", action=None):
    return {
        "start_id": start.lower(), "start_label": start_label, "start_name": start,
        "relation": relation, "action": action,
        "end_id": end.lower().replace(" ", "-"), "end_label": "Technology", "end_name": end,
        "timestamp": ts, "source_id": source, "text": text,
    }


JUNE = [
    edge("Engineer_A", "ARGUED_AGAINST", "AWS", "2023-06-02T10:00:00Z", "slack-1", "AWS costs doubled"),
    edge("Engineer_B", "ADVOCATED_FOR", "Cloud SQL", "2023-06-20T10:00:00Z", "jira-2", "Managed backups"),
    edge("Use managed database", "AFFECTS", "Cloud SQL", "2023-06-20T10:00:00Z", "jira-2",
         "Managed backups", start_label="Decision", action="adopted"),
]
JULY = [edge("Engineer_A", "ADVOCATED_FOR", "GCP", "2023-07-05T10:00:00Z", "slack-3", "GCP is cheaper")]


class FakeGraph:
    def __init__(self, rows, error=None):
        self.rows, self.error, self.queries = rows, error, []

    def run(self, query):
        self.queries.append(query)
        if self.error and "start_id" in query:
            raise self.error
        return self.rows


# --- reading the period --------------------------------------------------------------

@pytest.mark.parametrize(
    ("text", "start", "end", "label"),
    [
        ("June 2023", (2023, 6), (2023, 7), "June 2023"),
        ("Sept. 2023", (2023, 9), (2023, 10), "September 2023"),
        ("2023-12", (2023, 12), (2024, 1), "December 2023"),
        ("Q2 2023", (2023, 4), (2023, 7), "April 2023 to June 2023"),
        ("2023 Q4", (2023, 10), (2024, 1), "October 2023 to December 2023"),
        ("2023", (2023, 1), (2024, 1), "2023"),
        ("2022-2023", (2022, 1), (2024, 1), "2022 to 2023"),
        ("March to June 2023", (2023, 3), (2023, 7), "March 2023 to June 2023"),
        ("between March 2023 and June 2023", (2023, 3), (2023, 7), "March 2023 to June 2023"),
        ("June and July 2023", (2023, 6), (2023, 8), "June 2023 to July 2023"),
        ("November to February 2023", (2022, 11), (2023, 3), "November 2022 to February 2023"),
        ("from June 2023 until August 2023", (2023, 6), (2023, 9), "June 2023 to August 2023"),
    ],
)
def test_periods_are_read_from_the_question(text, start, end, label) -> None:
    period = asked_period(f"Summarize the debates in {text}?")
    assert period == [Window(date(*start, 1), date(*end, 1))]
    assert windows_label(period) == label


@pytest.mark.parametrize(
    ("text", "label"),
    [
        ("on 2023-06-14", "14 June 2023"),
        ("from 10 to 14 June 2023", "10 June 2023 to 14 June 2023"),
        ("before June 2023", "the time before June 2023"),
        ("before 2023", "the time before 2023"),
        ("since 2023", "the time since 2023"),
        ("after 14 June 2023", "the time since 15 June 2023"),
        ("from June 2023 onwards", "the time since June 2023"),
        ("in June 2023 compared with October 2023", "June 2023 and October 2023"),
        ("in June and October 2023", "June 2023 and October 2023"),
    ],
)
def test_days_open_ended_and_separate_periods_are_summarized_too(text, label) -> None:
    assert windows_label(asked_period(f"Summarize what happened {text}")) == label


@pytest.mark.parametrize("text", ["in June", "of the cache layer"])
def test_a_question_without_a_year_has_no_period(text) -> None:
    assert asked_period(f"Summarize what happened {text}") == []


def test_only_broad_questions_get_a_period_summary() -> None:
    assert asked_period("What happened in June 2023?")
    assert asked_period("What was decided in June 2023?")
    assert asked_period("Who argued against AWS in June 2023?") == []
    assert asked_period("Why did we move from AWS to GCP in 2023?") == []


def test_query_covers_whole_months_and_passes_the_guard() -> None:
    query = period_query(date_windows("December 2023"))
    assert "r.timestamp >= datetime('2023-12-01T00:00:00Z')" in query
    assert "r.timestamp < datetime('2024-01-01T00:00:00Z')" in query
    assert validate_cypher(query, max_rows=MAX_EDGES) == query


# --- choosing and splitting the facts ------------------------------------------------

def test_named_technology_keeps_whole_messages_about_it() -> None:
    facts = facts_for("Summarize the Cloud SQL debate in June 2023", JUNE)
    assert {f.source_id for f in facts} == {"jira-2"} and len(facts) == 2
    assert {f.source_id for f in facts_for("What did Engineer_A say in June 2023?", JUNE)} == {"slack-1"}


def test_a_question_that_names_nobody_keeps_every_fact() -> None:
    assert len(facts_for("What happened in June 2023?", JUNE)) == 3


def test_facts_are_split_by_month_and_big_months_into_parts() -> None:
    facts = facts_for("overview", JULY + JUNE)
    parts = split_by_month(facts, max_facts=2)
    assert [label for label, _ in parts] == ["June 2023, part 1 of 2", "June 2023, part 2 of 2", "July 2023"]
    assert [f for _, chunk in parts for f in chunk] == facts


# --- answers -------------------------------------------------------------------------

def test_one_month_is_answered_with_one_call_and_real_citations() -> None:
    llm, graph = PromptModel(), FakeGraph(JUNE)
    result = TemporalQAChain(llm, graph).ask("What happened in June 2023?")
    assert len(llm.prompts) == 1 and len(graph.queries) == 1
    assert "Period: June 2023" in llm.prompts[0]
    assert result.retrieval == "period" and result.cypher == graph.queries[0]
    assert result.citations == ["slack-1", "jira-2"]
    assert "made-up-77" not in result.answer
    assert [s.number for s in result.sources] == [1, 2]


def test_long_period_is_summarized_by_month_then_combined_and_reused() -> None:
    llm = PromptModel()
    chain = TemporalQAChain(llm, FakeGraph(JUNE + JULY))
    result = chain.ask("Give me an overview of June to July 2023")
    assert len(llm.prompts) == 3  # June, July, combined
    combined = llm.prompts[-1]
    assert combined.index("June 2023\nSummary") < combined.index("July 2023\nSummary")
    assert "made-up-77" not in combined
    assert result.citations == ["slack-1", "jira-2", "slack-3"]

    chain.ask("Recap June to July 2023")
    assert len(llm.prompts) == 4  # only the combining call is new


def test_changed_facts_are_not_answered_from_an_old_summary() -> None:
    llm = PromptModel()
    summarizer = PeriodSummarizer(llm)
    summarizer.answer("overview", facts_for("", JUNE + JULY))
    summarizer.answer("overview", facts_for("", JUNE[1:] + JULY))
    assert len(llm.prompts) == 5  # June again and the combining call; July is reused


def test_empty_period_says_so_without_calling_the_model() -> None:
    llm = PromptModel()
    result = TemporalQAChain(llm, FakeGraph([])).ask("What happened in June 2019?")
    assert llm.prompts == []
    assert "June 2019" in result.answer
    assert result.error is None and result.citations == [] and result.retrieval is None


def test_period_with_only_mentions_is_summarized_from_them() -> None:
    class Graph(FakeGraph):
        def run(self, query):
            self.queries.append(query)
            return self.rows if ":MENTIONS]" in query else []

    rows = [edge("Engineer_A", "MENTIONED", "Redis", "2023-10-12T10:00:00Z", "slack-9", "Redis is at 80%"),
            edge("Engineer_B", "MENTIONED", "GCP", "2023-10-13T10:00:00Z", "slack-10", "GCP bill is in")]
    llm, graph = PromptModel(), Graph(rows)
    result = TemporalQAChain(llm, graph).ask("What happened in October 2023?")
    assert result.retrieval == "period" and result.citations == ["slack-9", "slack-10"]
    assert ":MENTIONS]" in result.cypher and "Engineer_A mentioned Redis" in llm.prompts[0]

    result = TemporalQAChain(PromptModel(), Graph(rows)).ask("Summarize the Redis debate in October 2023")
    assert result.citations == ["slack-9"]


def test_mentions_are_not_read_when_the_period_has_claims() -> None:
    graph = FakeGraph(JUNE)
    TemporalQAChain(PromptModel(), graph).ask("What happened in June 2023?")
    assert not any(":MENTIONS]" in query for query in graph.queries)


def test_mentions_query_passes_the_guard_unchanged() -> None:
    query = mentions_query(date_windows("before 2022 or after 2024"))
    assert validate_cypher(query, max_rows=MAX_EDGES) == query


def test_open_ended_overview_uses_the_date_and_not_the_topic_summaries() -> None:
    class Topics:
        def __len__(self):
            return 1

        def relevant(self, question):
            raise AssertionError("topic summaries ignore the date")

    llm, graph = PromptModel(), FakeGraph(JUNE)
    chain = TemporalQAChain(llm, graph, communities=Topics())
    result = chain.ask("Summarize the changes since June 2023")
    assert result.retrieval == "period"
    assert "r.timestamp >= datetime('2023-06-01T00:00:00Z')" in graph.queries[0]
    assert "r.timestamp <" not in graph.queries[0]
    assert "Period: the time since June 2023" in llm.prompts[0]


def test_separate_months_leave_out_the_time_between() -> None:
    graph = FakeGraph(JUNE)
    TemporalQAChain(PromptModel(), graph).ask("Summarize June and October 2023")
    assert ("< datetime('2023-07-01T00:00:00Z')) OR (r.timestamp >= datetime('2023-10-01T00:00:00Z')"
            in graph.queries[0])


def test_refused_period_query_falls_back_to_normal_retrieval() -> None:
    llm, graph = PromptModel(), FakeGraph([], error=QueryError("bad query"))
    result = TemporalQAChain(llm, graph).ask("What happened in June 2023?")
    assert result.attempts[0].strategy == "generated"


def test_api_returns_the_period_answer_with_its_graph() -> None:
    chain = TemporalQAChain(PromptModel(), FakeGraph(JUNE), include_subgraph=True)
    app = FastAPI()
    app.include_router(build_router(SessionStore(lambda: ChatSession(chain))))
    body = TestClient(app).post("/ask", json={"question": "Summarize June 2023"}).json()
    assert body["retrieval"] == "period"
    assert [s["source_id"] for s in body["sources"]] == ["slack-1", "jira-2"]
    assert {e["source_id"] for e in body["subgraph"]["edges"]} == {"slack-1", "jira-2"}


# --- live (Neo4j with the 2023 messages) -----------------------------------------------

live = pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1", reason="Set RUN_NEO4J_TESTS=1 with Neo4j running."
)


@pytest.fixture(scope="module")
def reader():
    from rag import ingest
    from rag.config import RagSettings
    from rag.graph_client import Neo4jReader

    assert ingest.main(["--no-llm"]) == 0
    reader = Neo4jReader(RagSettings.from_env())
    yield reader
    reader.close()


@live
def test_live_month_holds_only_its_own_facts(reader) -> None:
    result = TemporalQAChain(PromptModel(), reader).ask("What happened in June 2023?")
    assert result.retrieval == "period"
    assert {f.date[:7] for f in result.timeline} == {"2023-06"}
    assert "slack-infra-2023-06-02-014" in result.citations


@live
def test_live_months_of_a_year_add_up_to_the_year(reader) -> None:
    def facts(period: str):
        return facts_for("", reader.run(period_query(date_windows(period))))

    year = facts("2023")
    months = [f for m in range(1, 13) for f in facts(f"2023-{m:02d}")]
    assert year and len(months) == len(year) and set(months) == set(year)


@live
def test_live_day_range_and_open_ended_summaries_keep_to_their_dates(reader) -> None:
    def dates(question: str):
        result = TemporalQAChain(PromptModel(), reader).ask(question)
        assert result.retrieval == "period"
        return {f.date for f in result.timeline}

    assert dates("What happened from 3 to 5 June 2023?") == {"2023-06-03", "2023-06-05"}
    assert dates("What happened on 2 June 2023?") == {"2023-06-02"}
    before, since = dates("Summarize everything before June 2023"), dates("Summarize everything since June 2023")
    assert before and max(before) < "2023-06-01" <= min(since)
    assert before | since == dates("Summarize 2023 to 2025")


@live
def test_live_topic_narrows_the_month(reader) -> None:
    rows = reader.run(period_query(date_windows("April 2023")))
    everything, narrowed = facts_for("", rows), facts_for("Summarize the FastAPI debate", rows)
    assert 0 < len(narrowed) < len(everything)
    assert "slack-backend-2023-04-19-011" in {f.source_id for f in narrowed}


@live
def test_live_days_with_only_mentions_are_summarized(reader) -> None:
    period = "11 to 27 October 2023"
    assert reader.run(period_query(date_windows(period))) == []
    result = TemporalQAChain(PromptModel(), reader).ask(f"What happened from {period}?")
    assert result.retrieval == "period" and result.citations
    assert all("2023-10-11" <= f.date <= "2023-10-27" and " mentioned " in f.fact for f in result.timeline)
