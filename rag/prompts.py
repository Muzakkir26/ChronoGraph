"""Prompt templates for question -> Cypher and for the cited answer."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

CYPHER_SYSTEM = """You translate questions about a company's engineering history into ONE read-only Cypher query for Neo4j.

{schema}

Rules:
- Use only the labels, relationship types and properties listed above.
- Read only: never use CREATE, MERGE, DELETE, SET, REMOVE, DROP, LOAD CSV or CALL.
- Always return the source message so the answer can be cited:
  return columns named fact, timestamp, source_id and, when available, text.
- Return timestamps so results can be put in date order; ORDER BY timestamp.
- timestamp values are DateTime, not strings. Filter by year with r.timestamp.year = 2023,
  and by date with r.timestamp >= datetime('2023-01-01T00:00:00Z'). Never use STARTS WITH on a timestamp.
- Decision nodes have no timestamp; use the relationship's timestamp.
- Match technologies by lowercase id, e.g. {{id: 'aws'}}.
- End with LIMIT {max_rows} or less.
- Output only the Cypher query, with no explanation and no code fences."""

CYPHER_EXAMPLES = [
    (
        "Who argued against AWS?",
        "MATCH (p:Person)-[r:ARGUED_AGAINST]->(t:Technology {id: 'aws'})\n"
        "OPTIONAL MATCH (m:Message {id: r.source_id})\n"
        "RETURN p.name + ' argued against ' + t.name AS fact, r.timestamp AS timestamp, "
        "r.source_id AS source_id, m.text AS text\n"
        "ORDER BY timestamp LIMIT 25",
    ),
    (
        "What decisions affected Redis in 2025?",
        "MATCH (d:Decision)-[r:AFFECTS]->(t:Technology {id: 'redis'})\n"
        "WHERE r.timestamp.year = 2025\n"
        "OPTIONAL MATCH (m:Message {id: r.source_id})\n"
        "RETURN d.summary + ' (' + r.action + ' ' + t.name + ')' AS fact, r.timestamp AS timestamp, "
        "r.source_id AS source_id, m.text AS text\n"
        "ORDER BY timestamp LIMIT 25",
    ),
    (
        "Why did we replace Memcached?",
        "MATCH (d:Decision)-[r:AFFECTS {action: 'replaced'}]->(t:Technology {id: 'memcached'})\n"
        "OPTIONAL MATCH (d)-[:EVIDENCED_BY]->(m:Message)\n"
        "RETURN d.summary + ' (replaced ' + t.name + ')' AS fact, r.timestamp AS timestamp, "
        "r.source_id AS source_id, m.text AS text\n"
        "ORDER BY timestamp LIMIT 25",
    ),
    (
        "Why did we move from AWS to GCP in 2023, and what were the main concerns?",
        "MATCH (a)-[r:ADVOCATED_FOR|ARGUED_AGAINST|AFFECTS]->(t:Technology)\n"
        "WHERE t.id IN ['aws', 'gcp'] AND r.timestamp.year = 2023\n"
        "OPTIONAL MATCH (m:Message {id: r.source_id})\n"
        "RETURN coalesce(a.name, a.summary) + ' ' + toLower(replace(type(r), '_', ' ')) + ' ' + t.name "
        "+ coalesce(' (' + r.action + ')', '') AS fact, r.timestamp AS timestamp, "
        "r.source_id AS source_id, m.text AS text\n"
        "ORDER BY timestamp LIMIT 50",
    ),
]


def cypher_prompt() -> ChatPromptTemplate:
    messages: list[tuple[str, str]] = [("system", CYPHER_SYSTEM)]
    for question, query in CYPHER_EXAMPLES:
        messages.append(("human", question))
        messages.append(("ai", query.replace("{", "{{").replace("}", "}}")))
    messages.append(("human", "{question}"))
    return ChatPromptTemplate.from_messages(messages)


ANSWER_SYSTEM = """You answer questions about a company's engineering history using ONLY the dated facts given.

Rules:
- Tell the story in date order.
- After every claim, cite its source in square brackets, e.g. [slack-arch-2025-02-14-001].
- Cite only source ids that appear in the facts.
- If the facts do not answer the question, say so plainly. Do not guess."""

ANSWER_HUMAN = """Question: {question}

Facts in date order:
{timeline}"""


def answer_prompt() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages([("system", ANSWER_SYSTEM), ("human", ANSWER_HUMAN)])


CONDENSE_SYSTEM = """You rewrite a follow-up question about a company's engineering history so it stands on its own.

Rules:
- Replace words like "it", "they", "that decision" and "then" with the technology, person, decision or year they refer to in the conversation.
- Keep the user's intent. Do not answer the question and do not add new facts.
- If the question already stands on its own, return it unchanged.
- Output only the rewritten question, on one line."""

CONDENSE_HUMAN = """Conversation so far:
{history}

Follow-up question: {question}

Standalone question:"""


def condense_prompt() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages([("system", CONDENSE_SYSTEM), ("human", CONDENSE_HUMAN)])


REPAIR_HUMAN = """Question: {question}

This Cypher query did not work:
{query}

Problem: {error}

Write a corrected query that follows every rule above. Output only the Cypher query."""


def repair_prompt() -> ChatPromptTemplate:
    """Second try at the Cypher query, with the first query and the reason it failed."""
    return ChatPromptTemplate.from_messages([("system", CYPHER_SYSTEM), ("human", REPAIR_HUMAN)])


COMMUNITY_SYSTEM = """You summarize one topic from a company's engineering history: a group of people, technologies and decisions that appear together.

Rules:
- Write 3 to 5 sentences in date order: what changed, who pushed for or against it, and why.
- After every claim, cite its source in square brackets, e.g. [slack-arch-2025-02-14-001].
- Cite only source ids that appear in the facts.
- Use only the facts given. Do not guess."""

COMMUNITY_HUMAN = """Members: {members}
Period: {period}

Facts in date order:
{timeline}"""


def community_prompt() -> ChatPromptTemplate:
    """Summary of one community of the graph, written once and reused."""
    return ChatPromptTemplate.from_messages([("system", COMMUNITY_SYSTEM), ("human", COMMUNITY_HUMAN)])


OVERVIEW_SYSTEM = """You answer broad questions about a company's engineering history from topic summaries.

Rules:
- Use ONLY the topic summaries given. Keep the story in date order.
- Keep the [source_id] citations from the summaries next to the claims they support.
- Cite only source ids that appear in the summaries.
- If the summaries do not answer the question, say so plainly. Do not guess."""

OVERVIEW_HUMAN = """Question: {question}

Topic summaries:
{summaries}"""


def overview_prompt() -> ChatPromptTemplate:
    """Answer to an overview question, built from community summaries."""
    return ChatPromptTemplate.from_messages([("system", OVERVIEW_SYSTEM), ("human", OVERVIEW_HUMAN)])


PERIOD_SYSTEM = """You summarize one period of a company's engineering history from dated facts.

Rules:
- Write ONE paragraph of 3 to 6 sentences in date order: what was debated, who was for or against it, and what was decided.
- After every claim, cite its source in square brackets, e.g. [slack-arch-2025-02-14-001].
- Cite only source ids that appear in the facts.
- "mentioned" only means the message talks about it: say what was discussed, never that it was supported, opposed or decided.
- If the question asks about something the facts do not mention, say so plainly.
- Use only the facts given. Do not guess."""

PERIOD_HUMAN = """Question: {question}
Period: {period}

Facts in date order:
{timeline}"""


def period_prompt() -> ChatPromptTemplate:
    """Summary of a month (or part of one), whatever the topics."""
    return ChatPromptTemplate.from_messages([("system", PERIOD_SYSTEM), ("human", PERIOD_HUMAN)])
