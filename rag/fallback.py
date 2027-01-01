"""Keyword retrieval used when the LLM-written Cypher finds nothing or keeps failing.

The query is built in code, not by the LLM: it matches the people, technologies
and decisions named in the question and returns every dated relationship that
touches them, within the dates the question gives (rag/dates.py). Terms are reduced
to id slugs ([a-z0-9._-]), so they are safe to place inside Cypher string literals,
and the query still goes through the guard.

One message often yields several facts that repeat its text. When there are more
facts than rows, every message keeps its best fact before any message gets a second
one, so a long history is thinned out instead of losing its latest events.
"""

from __future__ import annotations

import re
from typing import Optional

from graph.models import normalize_id
from rag.dates import Window, date_windows, without_dates

MAX_TERMS = 8

# Who was for or against something: the facts to keep first when rows run out.
STANCE_RELATIONS = ("ADVOCATED_FOR", "ARGUED_AGAINST")

# Relationships that carry a claim worth telling in a timeline.
FALLBACK_RELATIONS = (*STANCE_RELATIONS, "AFFECTS", "MADE", "SUPERSEDES")

STOPWORDS = frozenset(
    """
    a about after against all also an and any are around as at be because been before
    between both but by can could did do does done during each for from had has have
    how i in into is it its me more most my no not of off on or our out over same so
    some than that the their them then there these they this those through to too
    under until up us very was we were what when where which while who whom why will
    with would you your

    adopt adopted advocate advocated advocating argue argued arguing ask asked change changed changes
    concern concerns decide decided decision decisions discuss discussed history happen
    happened issue issues leave left main make made migrate migrated migration move moved
    pick picked push pushed reason
    reasons replace replaced replacement support supported switch switched team tell
    start started stop stopped use used using want wanted year years
    """.split()
)

_WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+#_-]*")


def search_terms(question: str) -> list[str]:
    """Entity-like words from the question as id slugs, in order, without stopwords or dates."""
    terms: list[str] = []
    for word in _WORD.findall(without_dates(question)):
        word = word.rstrip(".-_").lower()
        if len(word) < 2 or word in STOPWORDS:
            continue
        try:
            slug = normalize_id(word, label="Technology")
        except ValueError:
            continue
        if slug not in terms:
            terms.append(slug)
    return terms[:MAX_TERMS]


def _within(window: Window) -> str:
    """Cypher condition for facts dated in the window."""
    bounds = [
        f"r.timestamp {sign} datetime('{day.isoformat()}T00:00:00Z')"
        for sign, day in ((">=", window.start), ("<", window.end))
        if day
    ]
    return f"({' AND '.join(bounds)})"


def time_filter(windows: list[Window]) -> str:
    """Cypher condition for facts dated in any of the windows."""
    return f"({' OR '.join(_within(w) for w in windows)})"


def fallback_cypher(question: str, max_rows: int = 50) -> Optional[str]:
    """A read-only keyword query for the question, or None if it names nothing to search."""
    terms = search_terms(question)
    if not terms:
        return None

    term_list = ", ".join(f"'{t}'" for t in terms)
    names_end = (
        "a.id = term OR b.id = term "
        "OR toLower(coalesce(a.name, '')) = term OR toLower(coalesce(b.name, '')) = term"
    )
    match_any = (
        f"{names_end} "
        "OR toLower(coalesce(a.summary, '')) CONTAINS term "
        "OR toLower(coalesce(b.summary, '')) CONTAINS term"
    )
    where = [f"any(term IN [{term_list}] WHERE {match_any})"]
    windows = date_windows(question)
    if windows:
        where.append(time_filter(windows))

    stances = ", ".join(f"'{s}'" for s in STANCE_RELATIONS)
    return (
        f"MATCH (a)-[r:{'|'.join(FALLBACK_RELATIONS)}]->(b)\n"
        f"WHERE {' AND '.join(where)}\n"
        "OPTIONAL MATCH (m:Message {id: r.source_id})\n"
        f"WITH r, m, size([term IN [{term_list}] WHERE {names_end}]) AS named, "
        f"type(r) IN [{stances}] AS stance, "
        "coalesce(a.name, a.summary, a.id) + ' ' + toLower(replace(type(r), '_', ' ')) + ' ' "
        "+ coalesce(b.name, b.summary, b.id) + coalesce(' (' + r.action + ')', '') AS fact\n"
        "ORDER BY named DESC, stance DESC, fact\n"
        "WITH r.source_id AS source_id, r.timestamp AS timestamp, m.text AS text, "
        "collect({fact: fact, named: named}) AS facts\n"
        "UNWIND range(0, size(facts) - 1) AS rank\n"
        "WITH facts[rank].fact AS fact, facts[rank].named AS named, timestamp, source_id, text, rank\n"
        "RETURN fact, timestamp, source_id, text\n"
        f"ORDER BY rank, named DESC, timestamp DESC, fact LIMIT {max_rows}"
    )
