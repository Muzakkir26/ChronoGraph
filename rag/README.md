# rag/ — Temporal RAG engine

Turns a question into a read-only Cypher query, runs it on Neo4j, puts the
results in date order and asks the LLM for an answer that cites its sources.

```
question ──► LLM writes Cypher ──► cypher_guard (read-only, known schema, LIMIT)
         ──► Neo4j (READ session) ──► timeline (sorted, deduped, dated)
               │  rejected / refused ──► LLM repairs the query (once)
               │  nothing found      ──► keyword fallback query (built in code)
         ──► LLM writes answer with [source_id] citations ──► unknown ids dropped
         ──► answer segments + cited sources with highlight spans

overview question ──► community summaries (written once per topic) ──► cited answer
overview of a day, month, year or other span ──► every fact dated in it ──► one cited paragraph
```

| File | What it does |
|---|---|
| `schema.py` | Schema text for the prompt, built from `graph/models.py` |
| `prompts.py` | Question → Cypher prompt (with examples) and the answer prompt |
| `cypher_guard.py` | Rejects writes, procedure calls, extra statements (`UnsafeCypherError`), unknown labels/relations; caps LIMIT |
| `fallback.py` | Keyword query for the people/technologies/years a question names, used when nothing else finds facts |
| `dates.py` | Reads the dates in a question: the spans of time to filter by or to summarize |
| `citations.py` | Removes made-up citations, splits the answer into segments, finds highlight spans in each cited message |
| `communities.py` | Splits the graph into topics (communities), summarizes each one with citations, answers overview questions from them |
| `periods.py` | Summarizes any span of time a question names, month by month when it is long |
| `messages.py` | Reads the original message behind each citation (author, channel, link, full text) |
| `subgraph.py` | Reads the nodes and edges behind an answer, for the graph view |
| `ingest.py` | Fills the graph: cleaned messages → triples → Neo4j (`python -m rag.ingest`) |
| `timeline.py` | Converts result rows into dated facts in time order |
| `chain.py` | `TemporalQAChain.ask(question)` → `QAResult` (generated → repaired → fallback retrieval); `ChatSession` for conversations |
| `memory.py` | Last few turns of a conversation, and the check for follow-up questions |
| `llm.py` | Ollama (Llama 3) or OpenAI (GPT-4o), chosen by `RAG_LLM_PROVIDER` |
| `llm_errors.py` | Turns OpenAI/Ollama errors into a short reason for the API's 503, without the provider's text |
| `sessions.py` | One `ChatSession` per conversation id (idle ones expire, oldest dropped past a limit) |
| `api.py` | FastAPI routes: `POST /ask`, `DELETE /conversations/{id}`, `GET /communities`, `GET /communities/{id}` |
| `cli.py` | `python -m rag.cli "Why did we move from AWS to GCP?"`, or `--chat` for a conversation |

## Loading the graph

```bash
python -m rag.ingest --dry-run   # extract and validate only, prints the counts
python -m rag.ingest             # and write to Neo4j (creates the constraints and indexes)
python -m rag.cli "Why did we move from AWS to GCP in 2023, and what were the main concerns?"
```

`rag/ingest.py` reads `ingestion/data/cleaned_messages.json`, extracts triples with
`extraction/triple_extractor.py` and writes them with `graph/data_loader.py`. It uses Llama 3
when Ollama is running and the rule-based extractor otherwise (`--no-llm` forces the rules).
Loading again replaces the relationships of each message, so nothing is duplicated.

Before loading, `extraction/validator.py` checks every triple against its own message. A triple
that names a person, technology or decision the message does not support, or has the wrong date,
is dropped and listed under `Rejected:` with the reason. If nothing usable is left of an LLM reply,
or the reply cites another message, the rules handle that message and the load goes on.

## Retrieval: repair and fallback

`TemporalQAChain.retrieve()` tries up to three ways to find facts, and
`QAResult.retrieval` says which one worked:

| Strategy | When |
|---|---|
| `generated` | The LLM's Cypher passed the guard and found rows. |
| `repaired` | The guard rejected the query for a schema mistake (unknown label, no RETURN, ...) or Neo4j refused it (`Neo.ClientError.Statement.*`, raised as `QueryError`). The LLM gets the query and the error and writes it again, `max_repairs` times (default 1). |
| `fallback` | No rows, or every repair failed. `rag/fallback.py` builds a query from the names, technologies and dates in the question (`"Why did we replace Memcached in 2025?"` → terms `['memcached']`, dates in 2025) and returns the dated relationships that touch them. If there are more than `max_rows`, each message keeps its best fact before any gets a second one, so late events are not cut off. |

The fallback keeps only facts dated in the time the question gives (`date_windows` in `rag/dates.py`):

| Question says | Facts kept |
|---|---|
| `in June 2023`, `in Q2 2023`, `on 14 June 2023` | that month, quarter or day |
| `between 2022 and 2024`, `March to June 2023`, `10 to 14 June 2023` | the whole range, both ends included |
| `in 2022 and 2024`, `June, July and October 2023`, `10, 12 and 14 June 2023` | only the years, months or days listed |
| `before 2023`, `after June 2023` | up to, or from the end of, that period |
| `since 2023`, `2023 onwards`, `until June 2023`, `by June 2023` | the named period is included |
| `after 2021 and before 2024` | the time between |

A month without a year ("in June") does not filter. The dates are also left out of the search words.

Unsafe queries (writes, `CALL`, several statements) raise `UnsafeCypherError` and are never
repaired or replaced, so the graph is not touched. Connection and auth errors are not
`QueryError`s and still reach the API as 503. `QAResult.attempts` lists each try with its
query, row count and error. Turn the fallback off with `TemporalQAChain(..., use_fallback=False)`.

## Citation highlighting

Citations in the answer that look like source ids (`[slack-9999-001]`) but are not in the
timeline are removed from the answer. Each real source gets a number in order of first use, and
the result carries what the chat UI needs to show and highlight it:

- `segments`: the answer split into text and citation pieces; joined, they give the answer back
- `sources`: per cited message, its number, date, text, the facts it supports and `highlights`,
  the character spans of the message text that match the words of the sentences citing it
  (e.g. "AWS bill doubled" in "Our AWS bill doubled after the migration")
- each timeline item's `citation_number`, so the timeline can mark cited facts

## Original message behind a citation

With `TemporalQAChain(..., include_messages=True)` (on for the HTTP API), each cited source also
carries its stored message. One fixed query reads them by id, so the text and highlights do not
depend on whether the LLM's own query returned `text`. If a message is missing, or Neo4j refuses
the query, `citation` is null and the source keeps the text it had.

Over HTTP this is `sources[].citation`, in the shape of `CitationItem` in `api/schemas.py`, which
is also the frontend's `Citation` type: `id`, `source`, `label` ("Slack #infra, 14 Mar",
"Jira OPS-212", "GitHub PR #88"), `timestamp`, `author`, `channelOrRepo`, `excerpt`, `url`.
Links that are not `http(s)` are left out.

## Graph behind an answer

With `TemporalQAChain(..., include_subgraph=True)` (on for the HTTP API), `QAResult.subgraph`
holds the people, technologies and decisions behind the answer and the dated claims between
them. One fixed query reads every claim made in the cited messages, or in the whole timeline
when the answer cites none. If Neo4j refuses that query, the answer is returned with an empty graph.

## Community summaries

Broad questions ("Give me an overview of the main changes", "Summarize the history of
the cache layer") need more than one Cypher query can return. `rag/communities.py`
handles them in the GraphRAG way:

1. One fixed read-only query (`EDGES_QUERY`, checked by the guard) loads every dated claim:
   `ADVOCATED_FOR`, `ARGUED_AGAINST`, `AFFECTS`, `MADE`, `SUPERSEDES`, with its source message.
2. People, technologies and decisions linked by those claims form communities: connected
   components, with any component over 12 nodes split by weighted label propagation.
   Each node is in one community, the result is the same on every run, and communities
   with fewer than 2 facts are skipped. A fact that links two communities is kept in both.
3. The LLM writes a 3–5 sentence summary of each community's timeline, citing sources.
   Made-up citations are removed, as for normal answers.
4. `CommunityIndex.relevant(question)` picks the communities whose members the question
   names, or the largest ones when it names none.

`TemporalQAChain(..., communities=index)` answers questions that ask for an overview,
summary, key decisions or "what happened" from the chosen summaries, without writing
Cypher. `retrieval` is then `communities`, and `timeline`, `sources` and `segments` come
from the cited facts as usual. Without an index, or for specific questions, the normal
generated → repaired → fallback retrieval runs.

```python
index = CommunityIndex.build(reader, llm)             # one LLM call per community
chain = TemporalQAChain(llm, reader, communities=index)
chain.ask("Give me an overview of the main changes")  # retrieval == "communities"
```

Over HTTP, `GET /communities` lists each community's `id`, `title`, `start_date`,
`end_date`, `fact_count`, `members` (`id`, `label`, `name`, `degree`), `summary` and
`citations`. `GET /communities/{id}` adds its `timeline`, and returns 404 for an unknown id.
The summaries are written on the first `GET /communities` and kept. From then on the
shared chain behind `/ask` uses them for overview questions. If the LLM or Neo4j
is not available, the route returns 503.

## Period summaries

"What happened in June 2023?" or "Summarize the debates from March to June 2023" is
answered from everything dated in that period, with or without a community index:

1. `date_windows` reads the time, with the same rules as the fallback (table above): a day, month,
   quarter, year or range, an open-ended period ("since June 2023") or separate months
   ("June and October 2023"). A month without a year is left to the other strategies.
2. One fixed read-only query loads every dated claim in the period (at most 2000, oldest first).
   If the question names a person or technology ("Summarize the Redis debate in 2025"),
   only the messages that mention it are kept.
   If no claim was made in that time, the people and technologies its messages mention are loaded
   instead, and the summary says what was discussed without calling it a decision.
3. Facts from a single month become one paragraph with one LLM call. For a longer period, or a month with
   more than 60 facts, each part is summarized first (up to 4 calls at a time) and the
   parts are then combined. The part summaries are kept and reused as long as their facts do not change.

`retrieval` is then `period`. If nothing is dated in the period, the answer says so and the
LLM is not called. Questions about one fact ("Who argued against AWS in June 2023?") still
get their own Cypher query.

## Follow-up questions

`ChatSession` keeps the last 5 turns. When a new question leans on an earlier one
("And who pushed for the replacement?"), the LLM first rewrites it as a standalone
question ("Who advocated for GCP in 2023?") and only then writes Cypher. Questions
that already stand alone skip that extra call. Turns whose query was rejected are
not remembered. `QAResult.standalone_question` shows how a question was understood.

```python
session = ChatSession(TemporalQAChain(llm, reader))
session.ask("Who argued against AWS in 2023?")
session.ask("And who pushed for the replacement?")   # resolved using the first turn
session.reset()                                       # start a new conversation
```

## HTTP API

`api/main.py` mounts the routes:

```python
from rag.api import build_router, default_store
app.include_router(build_router(default_store))   # factory: built on the first request
```

Start the API with `uvicorn api.main:app --reload --port 8000`. `/health` works before
Neo4j or the LLM is set up. If the engine cannot be built or Neo4j/the LLM cannot be
reached, `/ask` returns **503** with the reason in `detail`. The same goes for errors the LLM
itself returns: no credits, rate limit, rejected key, model not found. The provider's own
message is not passed on, because it can contain part of the API key. The Next.js app at
`http://localhost:3000` may call the API from the browser; set `CORS_ORIGINS`
(comma-separated) to allow other origins.

`POST /ask` with `{"question": "Who argued against AWS?"}` starts a conversation.
Send the returned `conversation_id` with the next question so follow-ups keep context:

```json
{"question": "Why did they?", "conversation_id": "<id from the first reply>"}
```

The reply has `answer`, `citations` (source ids used in the answer), `timeline`
(`date`, `timestamp`, `fact`, `source_id`, `text`, `citation_number`, oldest first), `cypher`,
`standalone_question` and `error` (set when no query could be run). For citation highlighting
it also has `answer_segments` (`text`, `source_id`, `number`) and `sources` (`number`,
`source_id`, `date`, `timestamp`, `text`, `facts`, `highlights: [{start, end}]`, `citation`). `retrieval`
(`generated`, `repaired`, `fallback`, `communities` or `period`) and `attempts` (`strategy`, `cypher`, `rows`, `error`)
show how the facts were found.
`subgraph` has the graph behind the answer in the shape of `GraphViewResponse` in
`api/schemas.py`: `nodes` (`id`, `label`, `type`) and `edges` (`id`, `source`, `target`,
`relation`, `timestamp`, `source_id`, `action`), oldest edge first.

```json
{
  "answer": "In March 2023 Engineer_A said the AWS bill doubled [slack-1042].",
  "answer_segments": [
    {"text": "In March 2023 Engineer_A said the AWS bill doubled ", "source_id": null, "number": null},
    {"text": "[slack-1042]", "source_id": "slack-1042", "number": 1},
    {"text": ".", "source_id": null, "number": null}
  ],
  "sources": [{"number": 1, "source_id": "slack-1042", "date": "2023-03-14",
               "text": "Our AWS bill doubled after the migration to EKS.",
               "facts": ["Engineer_A argued against AWS"], "highlights": [{"start": 4, "end": 20}]}],
  "retrieval": "generated"
}
```
`DELETE /conversations/{id}` clears a conversation (404 if it is not open).

Cypher queries must return `fact`, `timestamp`, `source_id` and, if available, `text`.

`graph/data_loader.py` stores every `timestamp` as a Neo4j DateTime, not a string,
and Decision nodes carry no timestamp of their own (use the relationship's).
Filter with `r.timestamp.year = 2023` or `r.timestamp >= datetime('2023-01-01T00:00:00Z')`.
The guard rewrites string filters such as `r.timestamp STARTS WITH '2023'`, which
would otherwise match nothing.

```bash
python -m pip install -r rag/requirements.txt
python -m pytest tests/test_rag_week1.py tests/test_rag_contract.py tests/test_rag_memory.py tests/test_rag_api.py tests/test_api_integration.py tests/test_rag_week3.py tests/test_rag_communities.py tests/test_rag_ingest.py tests/test_rag_subgraph.py tests/test_rag_llm_errors.py tests/test_rag_periods.py tests/test_rag_messages.py tests/test_rag_dates.py -v   # no Neo4j or LLM needed

# live check (Neo4j running; loads data/mock and the 2023 messages first)
RUN_NEO4J_TESTS=1 python -m pytest tests/test_rag_contract.py tests/test_rag_week3.py tests/test_rag_communities.py tests/test_rag_ingest.py tests/test_rag_subgraph.py tests/test_rag_periods.py tests/test_rag_messages.py tests/test_rag_dates.py -k live -v
```
