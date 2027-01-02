"""Period summaries: turn the debates of a day, month, year or any span of time into one cited paragraph.

Community summaries (rag/communities.py) group the graph by topic, so they cannot
answer "What happened in June 2023?". Here the graph is cut by time instead:

1. ``date_windows`` (rag/dates.py) reads the time from the question ("June 2023", "Q2 2023",
   "March to June 2023", "10 to 14 June 2023", "since 2024", "June and October 2023").
2. ``period_query`` loads every dated claim made in it with one fixed query. When the
   question also names people or technologies, only their messages are kept.
   If no claim was made in that time, ``mentions_query`` loads what was talked about instead.
3. ``PeriodSummarizer`` writes the summary. More than one month, or a month with more
   than ``MAX_FACTS_PER_SUMMARY`` facts, is summarized part by part first and the parts
   are then combined, so a long period still fits in the model's context.
"""

from __future__ import annotations

import re
from collections import OrderedDict
from threading import Lock
from typing import Any, Mapping, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser

from rag.citations import clean_answer
from rag.communities import MAX_EDGES, edges_from_rows, edges_query, looks_like_overview
from rag.cypher_guard import validate_cypher
from rag.dates import Window, date_windows, month_label, without_dates
from rag.fallback import time_filter
from rag.prompts import overview_prompt, period_prompt
from rag.timeline import TimelineFact, build_timeline, format_timeline

MAX_FACTS_PER_SUMMARY = 60
MAX_PARALLEL_CALLS = 4
MAX_CACHED_SUMMARIES = 128

_ASKS_WHAT = re.compile(
    r"\bwhat\s+(?:was|were|got)\s+(?:discussed|debated|decided)\b|\bwhat\s+changed\b|\bthe\s+debates?\b",
    re.IGNORECASE,
)


def asked_period(question: str) -> list[Window]:
    """The time to summarize; empty when the question names none or is not a broad one."""
    if looks_like_overview(question) or _ASKS_WHAT.search(question):
        return date_windows(question)
    return []


def period_query(period: list[Window]) -> str:
    return validate_cypher(edges_query(MAX_EDGES, where=time_filter(period)), max_rows=MAX_EDGES)


def mentions_query(period: list[Window]) -> str:
    """What the messages of the period mention, in the same columns as ``period_query``."""
    query = (
        "MATCH (m:Message)-[r:MENTIONS]->(b)\n"
        f"WHERE {time_filter(period)}\n"
        "OPTIONAL MATCH (p:Person)-[:AUTHORED]->(m)\n"
        "WITH m, r, b, head(collect(p)) AS a\n"
        "RETURN coalesce(a.id, m.author) AS start_id, 'Person' AS start_label, "
        "coalesce(a.name, m.author) AS start_name, 'MENTIONED' AS relation, null AS action, "
        "b.id AS end_id, labels(b)[0] AS end_label, coalesce(b.name, b.id) AS end_name, "
        "r.timestamp AS timestamp, r.source_id AS source_id, m.text AS text\n"
        f"ORDER BY timestamp, source_id, end_id LIMIT {MAX_EDGES}"
    )
    return validate_cypher(query, max_rows=MAX_EDGES)


def _words(text: Any) -> str:
    return " " + " ".join(re.findall(r"[a-z0-9.+#]*[a-z0-9+#]", str(text or "").lower())) + " "


def facts_for(question: str, rows: list[Mapping[str, Any]]) -> list[TimelineFact]:
    """The rows as dated facts, narrowed to the people and technologies the question names.

    A message that mentions one of them keeps all its facts, so the decision made in it
    stays next to the argument. If the question names nobody in the rows, all are kept.
    """
    asked = _words(without_dates(question))
    named = {
        row.get("source_id")
        for row in rows
        for end in ("start", "end")
        if row.get(f"{end}_label") in ("Person", "Technology")
        and any(
            words.strip() and words in asked
            for words in (_words(row.get(f"{end}_id")), _words(row.get(f"{end}_name")))
        )
    }
    kept = [row for row in rows if row.get("source_id") in named] if named else rows
    edges, _ = edges_from_rows(kept)
    return build_timeline(
        {"fact": e.fact.fact, "timestamp": e.fact.timestamp, "source_id": e.fact.source_id,
         "text": e.fact.text}
        for e in edges
    )


def split_by_month(
    facts: list[TimelineFact], max_facts: int = MAX_FACTS_PER_SUMMARY
) -> list[tuple[str, list[TimelineFact]]]:
    """(label, facts) per month in date order; a month over `max_facts` becomes several parts."""
    months: dict[str, list[TimelineFact]] = {}
    for fact in facts:
        if fact.timestamp:
            months.setdefault(month_label(fact.timestamp.date()), []).append(fact)
    parts: list[tuple[str, list[TimelineFact]]] = []
    for label, month in months.items():
        chunks = [month[i : i + max_facts] for i in range(0, len(month), max_facts)]
        for number, chunk in enumerate(chunks, 1):
            name = label if len(chunks) == 1 else f"{label}, part {number} of {len(chunks)}"
            parts.append((name, chunk))
    return parts


class PeriodSummarizer:
    """Writes period summaries, and keeps the parts so the next question can reuse them.

    A part is stored under its own facts, so a changed graph is never answered from an old summary.
    """

    def __init__(self, llm: BaseChatModel, max_facts: int = MAX_FACTS_PER_SUMMARY) -> None:
        if max_facts < 1:
            raise ValueError("max_facts must be at least 1")
        self.max_facts = max_facts
        self._summarize = period_prompt() | llm | StrOutputParser()
        self._combine = overview_prompt() | llm | StrOutputParser()
        self._cache: OrderedDict[tuple, str] = OrderedDict()
        self._lock = Lock()

    def answer(
        self, question: str, facts: list[TimelineFact], label: Optional[str] = None
    ) -> str:
        """`label` names the asked time; without it, a single part is named after its month."""
        parts = split_by_month(facts, self.max_facts)
        if len(parts) == 1:
            month, chunk = parts[0]
            return self._summarize.invoke(
                {"question": question, "period": label or month, "timeline": format_timeline(chunk)}
            )
        summaries = self._part_summaries(parts)
        text = "\n\n".join(f"{label}\n{summary}" for (label, _), summary in zip(parts, summaries))
        return self._combine.invoke({"question": question, "summaries": text})

    def _part_summaries(self, parts: list[tuple[str, list[TimelineFact]]]) -> list[str]:
        keys = [(label, tuple(chunk)) for label, chunk in parts]
        with self._lock:
            known = {key: self._cache[key] for key in keys if key in self._cache}
        missing = [key for key in keys if key not in known]
        written = self._summarize.batch(
            [
                {
                    "question": f"What was debated and decided in {label}?",
                    "period": label,
                    "timeline": format_timeline(list(chunk)),
                }
                for label, chunk in missing
            ],
            config={"max_concurrency": MAX_PARALLEL_CALLS},
        )
        for key, raw in zip(missing, written):
            known[key] = clean_answer(raw, list(key[1]))
        with self._lock:
            for key in keys:
                self._cache[key] = known[key]
                self._cache.move_to_end(key)
            while len(self._cache) > MAX_CACHED_SUMMARIES:
                self._cache.popitem(last=False)
        return [known[key] for key in keys]
