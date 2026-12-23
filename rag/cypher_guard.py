"""Checks that LLM-written Cypher is read-only and uses only the known schema."""

from __future__ import annotations

import re

from graph.models import ALLOWED_LABELS, ALLOWED_RELATIONS

WRITE_KEYWORDS = (
    "CREATE", "MERGE", "DELETE", "DETACH", "SET", "REMOVE", "DROP",
    "LOAD", "CALL", "FOREACH", "GRANT", "DENY", "REVOKE",
)

_FENCE = re.compile(r"^```(?:cypher)?\s*|\s*```$", re.IGNORECASE)
_STRING_LITERAL = re.compile(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"")
_LIMIT = re.compile(r"\bLIMIT\s+(\d+)\s*;?\s*$", re.IGNORECASE)
_LABEL = re.compile(r"\(\s*\w*\s*:\s*([A-Za-z_]\w*)")
_REL = re.compile(r"\[\s*\w*\s*:\s*([A-Za-z_|]+)")

# The loader stores timestamps as Neo4j DateTime, so string filters such as
# r.timestamp STARTS WITH '2023' or r.timestamp >= '2023-01-01' match nothing.
_TS = r"\b([A-Za-z_]\w*\.timestamp)"
_TS_STARTS_YEAR_MONTH = re.compile(_TS + r"\s+STARTS\s+WITH\s+'(\d{4})-(\d{2})'", re.IGNORECASE)
_TS_STARTS_YEAR = re.compile(_TS + r"\s+STARTS\s+WITH\s+'(\d{4})'", re.IGNORECASE)
_TS_COMPARE = re.compile(_TS + r"\s*(>=|<=|<>|>|<|=)\s*'(\d{4}-\d{2}-\d{2}[^']*)'")
_TS_COMPARE_REVERSED = re.compile(r"'(\d{4}-\d{2}-\d{2}[^']*)'\s*(>=|<=|<>|>|<|=)\s*" + _TS)


class CypherValidationError(ValueError):
    """Raised when generated Cypher is unsafe or does not match the schema."""


class UnsafeCypherError(CypherValidationError):
    """The query tries to write, call procedures or run several statements.

    Unlike a schema mistake, this is never sent back to the LLM for repair.
    """


def clean_cypher(raw: str) -> str:
    """Strip code fences, surrounding whitespace and a trailing semicolon."""
    text = _FENCE.sub("", raw.strip()).strip()
    return text.rstrip(";").strip()


def normalize_temporal_filters(query: str) -> str:
    """Rewrite string comparisons on timestamp properties into DateTime ones."""
    query = _TS_STARTS_YEAR_MONTH.sub(
        lambda m: f"{m[1]}.year = {int(m[2])} AND {m[1]}.month = {int(m[3])}", query
    )
    query = _TS_STARTS_YEAR.sub(lambda m: f"{m[1]}.year = {int(m[2])}", query)
    query = _TS_COMPARE.sub(lambda m: f"{m[1]} {m[2]} datetime('{m[3]}')", query)
    query = _TS_COMPARE_REVERSED.sub(lambda m: f"datetime('{m[1]}') {m[2]} {m[3]}", query)
    return query


def validate_cypher(raw: str, max_rows: int = 50) -> str:
    """Return a cleaned, safe query or raise CypherValidationError.

    - only one statement, read-only keywords
    - labels and relationship types must exist in the schema
    - a LIMIT is added when missing and capped at max_rows
    - string filters on timestamps are rewritten to DateTime comparisons
    """
    query = clean_cypher(raw)
    if not query:
        raise CypherValidationError("Empty query")

    # Look at code only, so words inside string literals do not trigger checks.
    code = _STRING_LITERAL.sub("''", query)

    if ";" in code:
        raise UnsafeCypherError("Only one statement is allowed")

    for keyword in WRITE_KEYWORDS:
        if re.search(rf"\b{keyword}\b", code, re.IGNORECASE):
            raise UnsafeCypherError(f"Write or procedure keyword not allowed: {keyword}")

    if not re.search(r"\b(MATCH|RETURN)\b", code, re.IGNORECASE):
        raise CypherValidationError("Query must MATCH and RETURN data")

    for label in _LABEL.findall(code):
        if label not in ALLOWED_LABELS:
            raise CypherValidationError(f"Unknown node label: {label}")

    for group in _REL.findall(code):
        for rel in filter(None, group.split("|")):
            if rel not in ALLOWED_RELATIONS:
                raise CypherValidationError(f"Unknown relationship type: {rel}")

    query = normalize_temporal_filters(query)

    match = _LIMIT.search(query)
    if match is None:
        query = f"{query}\nLIMIT {max_rows}"
    elif int(match.group(1)) > max_rows:
        query = query[: match.start()] + f"LIMIT {max_rows}"

    return query
