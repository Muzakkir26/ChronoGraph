"""Dates in a question: "before 2023" must not search inside 2023.

The live test at the bottom needs Neo4j (RUN_NEO4J_TESTS=1).
"""

from __future__ import annotations

import os
from datetime import date

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from rag.chain import TemporalQAChain
from rag.cypher_guard import validate_cypher
from rag.dates import Window, date_windows
from rag.fallback import fallback_cypher, search_terms
from rag.timeline import build_timeline


DAYS_10_12_14 = [("2023-06-10", "2023-06-11"), ("2023-06-12", "2023-06-13"), ("2023-06-14", "2023-06-15")]


def day(text):
    return date.fromisoformat(text) if text else None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # one period
        ("in 2023", [("2023-01-01", "2024-01-01")]),
        ("in June 2023", [("2023-06-01", "2023-07-01")]),
        ("in 2023-12", [("2023-12-01", "2024-01-01")]),
        ("in Q2 2023", [("2023-04-01", "2023-07-01")]),
        # one day
        ("on 2023-06-14", [("2023-06-14", "2023-06-15")]),
        ("on 14 June 2023", [("2023-06-14", "2023-06-15")]),
        ("on June 30th, 2023", [("2023-06-30", "2023-07-01")]),
        # ranges
        ("between 2022 and 2024", [("2022-01-01", "2025-01-01")]),
        ("from 2022 to 2024", [("2022-01-01", "2025-01-01")]),
        ("from March to June 2023", [("2023-03-01", "2023-07-01")]),
        ("from November to February 2023", [("2022-11-01", "2023-03-01")]),
        ("between 2023-06-01 and 2023-06-14", [("2023-06-01", "2023-06-15")]),
        ("since 2022 until 2024", [("2022-01-01", "2025-01-01")]),
        # day ranges that give the month or year once
        ("from 10 to 14 June 2023", [("2023-06-10", "2023-06-15")]),
        ("10-14 June 2023", [("2023-06-10", "2023-06-15")]),
        ("between 10th and 14th of June 2023", [("2023-06-10", "2023-06-15")]),
        ("from June 10 to 14, 2023", [("2023-06-10", "2023-06-15")]),
        ("June 10\u201314, 2023", [("2023-06-10", "2023-06-15")]),
        ("from June 10 to June 14, 2023", [("2023-06-10", "2023-06-15")]),
        ("from 28 May to 3 June 2023", [("2023-05-28", "2023-06-04")]),
        ("from 28 December to 3 January 2023", [("2022-12-28", "2023-01-04")]),
        ("on 10 and 14 June 2023", [("2023-06-10", "2023-06-11"), ("2023-06-14", "2023-06-15")]),
        ("from 10 to 31 June 2023", [("2023-06-01", "2023-07-01")]),
        ("from 2023-06-10 to 14 June 2023", [("2023-06-10", "2023-06-15")]),
        # lists
        ("in 2022 and 2024", [("2022-01-01", "2023-01-01"), ("2024-01-01", "2025-01-01")]),
        ("in June and October 2023", [("2023-06-01", "2023-07-01"), ("2023-10-01", "2023-11-01")]),
        ("in 2023 and 2024, again 2023", [("2023-01-01", "2025-01-01")]),
        # lists of three or more, with the month or year given once
        ("on 10, 12 and 14 June 2023", DAYS_10_12_14),
        ("on 10th, 12th, and 14th of June 2023", DAYS_10_12_14),
        ("on June 10, 12 and 14, 2023", DAYS_10_12_14),
        ("on June 10, June 12 or June 14, 2023", DAYS_10_12_14),
        ("on 1-3, 10 and 12 to 14 June 2023",
         [("2023-06-01", "2023-06-04"), ("2023-06-10", "2023-06-11"), ("2023-06-12", "2023-06-15")]),
        ("on June 28, 30 and July 2, 2023",
         [("2023-06-28", "2023-06-29"), ("2023-06-30", "2023-07-01"), ("2023-07-02", "2023-07-03")]),
        ("on 28, 30 June and 2 July 2023",
         [("2023-06-28", "2023-06-29"), ("2023-06-30", "2023-07-01"), ("2023-07-02", "2023-07-03")]),
        ("on 30 December and 2 January 2023", [("2022-12-30", "2022-12-31"), ("2023-01-02", "2023-01-03")]),
        ("on 10, 12 and 31 June 2023", [("2023-06-01", "2023-07-01")]),
        ("in May, June and October 2023", [("2023-05-01", "2023-07-01"), ("2023-10-01", "2023-11-01")]),
        ("in March to May and July 2023", [("2023-03-01", "2023-06-01"), ("2023-07-01", "2023-08-01")]),
        ("in November, December and February 2023", [("2022-11-01", "2023-01-01"), ("2023-02-01", "2023-03-01")]),
        ("in Q1, Q2 and Q4 2023", [("2023-01-01", "2023-07-01"), ("2023-10-01", "2024-01-01")]),
        ("in 2020, 2022 and 2024",
         [("2020-01-01", "2021-01-01"), ("2022-01-01", "2023-01-01"), ("2024-01-01", "2025-01-01")]),
        ("between 28 May and 3 June 2023", [("2023-05-28", "2023-06-04")]),
        ("between June 10 and June 14, 2023", [("2023-06-10", "2023-06-15")]),
        ("between March and June 2023", [("2023-03-01", "2023-07-01")]),
        # open-ended
        ("before 2023", [(None, "2023-01-01")]),
        ("prior to June 2023", [(None, "2023-06-01")]),
        ("after June 2023", [("2023-07-01", None)]),
        ("after 14 June 2023", [("2023-06-15", None)]),
        ("since June 2023", [("2023-06-01", None)]),
        ("from 2023 onwards", [("2023-01-01", None)]),
        ("in 2023 and earlier", [(None, "2024-01-01")]),
        ("until June 2023", [(None, "2023-07-01")]),
        ("by the end of 2023", [(None, "2024-01-01")]),
        ("before the end of 2023", [(None, "2024-01-01")]),
        ("after the start of 2023", [("2023-01-01", None)]),
        ("after 2021 and before 2024", [("2022-01-01", "2024-01-01")]),
        ("before 2022 or after 2024", [(None, "2022-01-01"), ("2025-01-01", None)]),
        # not a filter, or not a real date
        ("in June", []),
        ("at all", []),
        ("on 2023-02-30", [("2023-02-01", "2023-03-01")]),
        ("on 2023-13-01", [("2023-01-01", "2024-01-01")]),
    ],
)
def test_windows_are_read_from_the_question(text, expected) -> None:
    windows = date_windows(f"Who argued against AWS {text}?")
    assert windows == [Window(day(start), day(end)) for start, end in expected]


@pytest.mark.parametrize(
    "text",
    ["on 14 June 2023", "in Q2 2023", "in 2023-06", "from March to June 2023", "from 2023 onwards",
     "from 10 to 14 June 2023", "from June 10 to 14, 2023",
     "on 10, 12 and 14 June 2023", "in June, July and October 2023",
     "before the end of 2023", "in 2023 and earlier"],
)
def test_dates_are_not_search_words(text) -> None:
    assert search_terms(f"Who argued against AWS {text}?") == ["aws"]


def test_fallback_query_with_two_windows_passes_the_guard_unchanged() -> None:
    query = fallback_cypher("Who argued against AWS before 2022 or after 2024?")
    assert validate_cypher(query) == query
    assert (
        "((r.timestamp < datetime('2022-01-01T00:00:00Z')) "
        "OR (r.timestamp >= datetime('2025-01-01T00:00:00Z')))" in query
    )


def test_no_date_means_no_time_filter() -> None:
    assert "datetime(" not in fallback_cypher("Who argued against AWS?")


def test_chain_fallback_uses_the_dates() -> None:
    class Graph:
        queries: list[str] = []

        def run(self, query):
            self.queries.append(query)
            if len(self.queries) == 1:
                return []
            return [{"fact": "Engineer_A argued against AWS", "timestamp": "2022-11-02T10:00:00Z",
                     "source_id": "slack-1", "text": "AWS costs doubled"}]

    graph = Graph()
    llm = FakeListChatModel(responses=[
        "MATCH (p:Person)-[r:ARGUED_AGAINST]->(t:Technology) RETURN p.name AS fact",
        "Engineer_A argued against AWS [slack-1].",
    ])
    result = TemporalQAChain(llm, graph).ask("Who argued against AWS before 2023?")
    assert result.retrieval == "fallback" and result.citations == ["slack-1"]
    assert "r.timestamp < datetime('2023-01-01T00:00:00Z')" in graph.queries[1]
    assert "r.timestamp >=" not in graph.queries[1]


# --- live (Neo4j with the 2023 messages) -----------------------------------------------

@pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running to test date filters on loaded data.",
)
def test_live_windows_split_the_history_without_gaps_or_overlap() -> None:
    from rag.config import RagSettings
    from rag.graph_client import Neo4jReader
    from rag.ingest import main as ingest

    ingest(["--no-llm"])  # safe to repeat
    reader = Neo4jReader(RagSettings.from_env())

    def facts(text):
        query = validate_cypher(fallback_cypher(f"What was said about AWS {text}?", 1000), max_rows=1000)
        return {(f.fact, f.source_id, f.timestamp) for f in build_timeline(reader.run(query))}

    try:
        everything = facts("")
        before, during, after = facts("before June 2023"), facts("in June 2023"), facts("after June 2023")
        since, until = facts("since June 2023"), facts("until June 2023")
    finally:
        reader.close()

    assert before and during and after
    assert before | during | after == everything
    assert not (before & during or during & after or before & after)
    assert since == during | after and until == before | during
    assert all((t.year, t.month) == (2023, 6) for _, _, t in during)
