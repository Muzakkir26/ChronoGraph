"""Citation highlighting: link each [source_id] in the answer to its source message.

The frontend gets three things:

- the answer split into segments, where a citation segment carries its source id
  and a number ([1], [2], ...) in order of first use
- one entry per cited source with its date, message text, the facts it supports
  and the character spans in that text that the answer leans on
- the number of each timeline fact that was cited, so the timeline can mark it

Ids that look like sources but are not in the timeline are removed from the
answer, so a made-up citation is never shown to the user.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Mapping, Optional

from rag.fallback import STOPWORDS
from rag.messages import SourceMessage
from rag.timeline import TimelineFact

_CITATION = re.compile(r"\[([A-Za-z0-9._-]+)\]")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_CONTENT_WORD = re.compile(r"[A-Za-z][A-Za-z0-9+#-]{2,}")

MAX_HIGHLIGHTS = 8


@dataclass(frozen=True)
class AnswerSegment:
    text: str
    source_id: Optional[str] = None  # set for citation segments
    number: Optional[int] = None


@dataclass(frozen=True)
class Highlight:
    start: int
    end: int


@dataclass
class CitedSource:
    number: int
    source_id: str
    date: str
    timestamp: Optional[datetime]
    text: Optional[str]
    facts: list[str] = field(default_factory=list)
    highlights: list[Highlight] = field(default_factory=list)
    message: Optional[SourceMessage] = None


def _looks_like_source_id(token: str) -> bool:
    # Real ids are slugs such as slack-arch-2025-02-14-001 or gh-pr-7.
    return "-" in token and any(ch.isdigit() for ch in token)


def clean_answer(answer: str, facts: list[TimelineFact]) -> str:
    """Drop [ids] that look like sources but are not in the timeline."""
    known = {f.source_id for f in facts if f.source_id}

    def keep_or_drop(match: re.Match) -> str:
        token = match.group(1)
        if token in known or not _looks_like_source_id(token):
            return match.group(0)
        return ""

    cleaned = _CITATION.sub(keep_or_drop, answer)
    cleaned = re.sub(r"[ \t]+([.,;:!?])", r"\1", cleaned)
    return re.sub(r"[ \t]{2,}", " ", cleaned).strip()


def citation_numbers(citations: list[str]) -> dict[str, int]:
    return {source_id: i for i, source_id in enumerate(citations, start=1)}


def segment_answer(answer: str, citations: list[str]) -> list[AnswerSegment]:
    """Split the answer into text and citation segments; unknown [x] stay as text."""
    numbers = citation_numbers(citations)
    segments: list[AnswerSegment] = []
    pos = 0
    for match in _CITATION.finditer(answer):
        source_id = match.group(1)
        if source_id not in numbers:
            continue
        if match.start() > pos:
            segments.append(AnswerSegment(answer[pos : match.start()]))
        segments.append(AnswerSegment(match.group(0), source_id, numbers[source_id]))
        pos = match.end()
    if pos < len(answer):
        segments.append(AnswerSegment(answer[pos:]))
    return segments


def _claim_words(answer: str, source_id: str) -> set[str]:
    """Content words of the answer sentences that cite this source."""
    marker = f"[{source_id}]"
    words: set[str] = set()
    for sentence in _SENTENCE_END.split(answer):
        if marker not in sentence:
            continue
        sentence = _CITATION.sub(" ", sentence)
        words |= {w.lower() for w in _CONTENT_WORD.findall(sentence)} - STOPWORDS
    return words


def highlight_spans(text: str, words: set[str]) -> list[Highlight]:
    """Spans of `text` matching `words` (case-insensitive, whole words), merged when adjacent."""
    if not text or not words:
        return []
    pattern = re.compile(
        r"(?<![A-Za-z0-9])(" + "|".join(sorted(map(re.escape, words), key=len, reverse=True)) + r")(?![A-Za-z0-9])",
        re.IGNORECASE,
    )
    spans: list[list[int]] = []
    for match in pattern.finditer(text):
        start, end = match.span()
        # Join "AWS bill" into one span when only spaces separate two matches.
        if spans and text[spans[-1][1] : start].strip() == "":
            spans[-1][1] = end
        else:
            spans.append([start, end])
    return [Highlight(s, e) for s, e in spans[:MAX_HIGHLIGHTS]]


def cited_sources(answer: str, facts: list[TimelineFact], citations: list[str]) -> list[CitedSource]:
    """One entry per cited source id, numbered in order of first use."""
    by_source: dict[str, list[TimelineFact]] = {}
    for fact in facts:
        if fact.source_id:
            by_source.setdefault(fact.source_id, []).append(fact)

    sources: list[CitedSource] = []
    for number, source_id in enumerate(citations, start=1):
        supporting = by_source.get(source_id, [])
        if not supporting:
            continue
        first = supporting[0]
        text = next((f.text for f in supporting if f.text), None)
        sources.append(
            CitedSource(
                number=number,
                source_id=source_id,
                date=first.date,
                timestamp=first.timestamp,
                text=text,
                facts=[f.fact for f in supporting],
                highlights=highlight_spans(text or "", _claim_words(answer, source_id)),
            )
        )
    return sources


def attach_messages(
    answer: str, sources: list[CitedSource], messages: Mapping[str, SourceMessage]
) -> None:
    """Add the original message to each source and highlight its stored text."""
    for source in sources:
        message = messages.get(source.source_id)
        if message is None:
            continue
        source.message = message
        source.text = message.text
        source.highlights = highlight_spans(message.text, _claim_words(answer, source.source_id))
