"""Period summaries: turn a month, quarter or year of debate into one cited paragraph.

Community summaries (rag/communities.py) group the graph by topic, so they cannot
answer "What happened in June 2023?". Here the graph is cut by time instead:

1. ``parse_period`` reads the period from the question ("June 2023", "2023-06",
   "Q2 2023", "March to June 2023", "2023").
2. ``period_query`` loads every dated claim made in it with one fixed query. When the
   question also names people or technologies, only their messages are kept.
3. ``PeriodSummarizer`` writes the summary. More than one month, or a month with more
   than ``MAX_FACTS_PER_SUMMARY`` facts, is summarized part by part first and the parts
   are then combined, so a long period still fits in the model's context.
"""

from __future__ import annotations

import re
from collections import OrderedDict
from dataclasses import dataclass
from datetime import date
from threading import Lock
from typing import Any, Mapping, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser

from rag.citations import clean_answer
from rag.communities import MAX_EDGES, edges_from_rows, edges_query, looks_like_overview
from rag.cypher_guard import validate_cypher
from rag.prompts import overview_prompt, period_prompt
from rag.timeline import TimelineFact, build_timeline, format_timeline

MAX_FACTS_PER_SUMMARY = 60
MAX_PARALLEL_CALLS = 4
MAX_CACHED_SUMMARIES = 128

MONTHS = (
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
)

_YEAR = r"(?:19|20)\d{2}"
_MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
    r"sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)
_POINT = (
    rf"(?:{_MONTH}\.?,?\s+(?:of\s+)?{_YEAR}|{_YEAR}-(?:0[1-9]|1[0-2])|"
    rf"q[1-4],?\s+(?:of\s+)?{_YEAR}|{_YEAR}\s+q[1-4]|{_YEAR})"
)
_FLAGS = re.IGNORECASE
_SINGLE = re.compile(rf"\b{_POINT}\b", _FLAGS)
_RANGE = re.compile(
    rf"\b(?P<between>between\s+)?(?P<first>{_POINT}|{_MONTH}|q[1-4])"
    rf"(?:\s+(?P<join>to|through|until|till|and)\s+|\s*[-\u2013]\s*)(?P<last>{_POINT})\b",
    _FLAGS,
)
# A single day, or an open-ended period, is left to the normal retrieval.
_DAY = re.compile(
    rf"\b(?:{_YEAR}-\d{{2}}-\d{{2}}|{_MONTH}\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+{_YEAR}|"
    rf"\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{_MONTH}\.?,?\s+{_YEAR})\b",
    _FLAGS,
)
_OPEN_ENDED = re.compile(
    rf"\b(?:before|after|since|until|till|by|prior\s+to|up\s+to)\s+"
    rf"(?:the\s+)?(?:(?:start|beginning|end)\s+of\s+)?{_POINT}\b|"
    rf"\b{_POINT}\s+(?:onwards?|and\s+(?:later|earlier))\b",
    _FLAGS,
)
_ASKS_WHAT = re.compile(
    r"\bwhat\s+(?:was|were|got)\s+(?:discussed|debated|decided)\b|\bwhat\s+changed\b|\bthe\s+debates?\b",
    _FLAGS,
)


@dataclass(frozen=True)
class Period:
    """Whole months, from the first day of `start` up to but not including `end`."""

    start: date
    end: date

    @property
    def label(self) -> str:
        last = _shift(self.end, -1)
        if self.start == last:
            return _month_label(self.start)
        if self.start.month == 1 and last.month == 12:
            years = (self.start.year, last.year)
            return str(years[0]) if years[0] == years[1] else f"{years[0]} to {years[1]}"
        return f"{_month_label(self.start)} to {_month_label(last)}"


def _month_label(day: date) -> str:
    return f"{MONTHS[day.month - 1]} {day.year}"


def _shift(first_of_month: date, months: int) -> date:
    index = first_of_month.year * 12 + first_of_month.month - 1 + months
    return date(index // 12, index % 12 + 1, 1)


def _point(text: str, year: Optional[int] = None) -> Period:
    """The period one expression names; `year` is used when the text has none."""
    text = text.lower()
    found = re.search(_YEAR, text)
    year = int(found[0]) if found else year
    assert year is not None  # callers pass a year for a bare month or quarter
    if quarter := re.search(r"q([1-4])", text):
        start = date(year, 3 * int(quarter[1]) - 2, 1)
        return Period(start, _shift(start, 3))
    if iso := re.search(r"\d{4}-(\d{2})", text):
        month = int(iso[1])
    elif name := re.match(_MONTH, text):
        month = [m[:3].lower() for m in MONTHS].index(name[0][:3]) + 1
    else:
        return Period(date(year, 1, 1), date(year + 1, 1, 1))
    start = date(year, month, 1)
    return Period(start, _shift(start, 1))


def parse_period(question: str) -> Optional[Period]:
    """The month, quarter, year or range a question names, or None if there is no single one."""
    if _DAY.search(question):
        return None
    if found := _RANGE.search(question):
        last = _point(found["last"])
        first = _point(found["first"], year=last.start.year)
        if first.start > last.start and not re.search(_YEAR, found["first"]):
            first = Period(_shift(first.start, -12), _shift(first.end, -12))  # "November to February 2023"
        if first.start >= last.end:
            return None
        # "June and July 2023" is one period; "June and October 2023" is not.
        is_list = (found["join"] or "").lower() == "and" and not found["between"]
        rest = question[: found.start()] + " " + question[found.end():]
        if (is_list and first.end != last.start) or _SINGLE.search(rest):
            return None
        return Period(first.start, last.end)
    if _OPEN_ENDED.search(question):
        return None
    points = {_point(match) for match in _SINGLE.findall(question)}
    return points.pop() if len(points) == 1 else None


def asked_period(question: str) -> Optional[Period]:
    """The period to summarize, or None when the question does not ask for a summary of one."""
    if looks_like_overview(question) or _ASKS_WHAT.search(question):
        return parse_period(question)
    return None


def period_query(period: Period) -> str:
    where = (
        f"r.timestamp >= datetime('{period.start.isoformat()}T00:00:00Z') "
        f"AND r.timestamp < datetime('{period.end.isoformat()}T00:00:00Z')"
    )
    return validate_cypher(edges_query(MAX_EDGES, where=where), max_rows=MAX_EDGES)


def _words(text: Any) -> str:
    return " " + " ".join(re.findall(r"[a-z0-9.+#]*[a-z0-9+#]", str(text or "").lower())) + " "


def facts_for(question: str, rows: list[Mapping[str, Any]]) -> list[TimelineFact]:
    """The rows as dated facts, narrowed to the people and technologies the question names.

    A message that mentions one of them keeps all its facts, so the decision made in it
    stays next to the argument. If the question names nobody in the rows, all are kept.
    """
    asked = _words(_RANGE.sub(" ", _SINGLE.sub(" ", question)))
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
            months.setdefault(_month_label(fact.timestamp.date()), []).append(fact)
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

    def answer(self, question: str, facts: list[TimelineFact]) -> str:
        parts = split_by_month(facts, self.max_facts)
        if len(parts) == 1:
            label, chunk = parts[0]
            return self._summarize.invoke(
                {"question": question, "period": label, "timeline": format_timeline(chunk)}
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
