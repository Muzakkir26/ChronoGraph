# rag/ — Temporal RAG engine

Turns a question into a read-only Cypher query, runs it on Neo4j, puts the
results in date order and asks the LLM for an answer that cites its sources.

```
question ──► LLM writes Cypher ──► cypher_guard (read-only, known schema, LIMIT)
         ──► Neo4j (READ session) ──► timeline (sorted, deduped, dated)
         ──► LLM writes answer with [source_id] citations ──► unknown ids dropped
```

| File | What it does |
|---|---|
| `schema.py` | Schema text for the prompt, built from `graph/models.py` |
| `prompts.py` | Question → Cypher prompt (with examples) and the answer prompt |
| `cypher_guard.py` | Rejects writes, procedure calls, extra statements, unknown labels/relations; caps LIMIT |
| `timeline.py` | Converts result rows into dated facts in time order |
| `chain.py` | `TemporalQAChain.ask(question)` → `QAResult`; `ChatSession` for conversations |
| `memory.py` | Last few turns of a conversation, and the check for follow-up questions |
| `llm.py` | Ollama (Llama 3) or OpenAI (GPT-4o), chosen by `RAG_LLM_PROVIDER` |
| `sessions.py` | One `ChatSession` per conversation id (idle ones expire, oldest dropped past a limit) |
| `api.py` | FastAPI routes: `POST /ask`, `DELETE /conversations/{id}` |
| `cli.py` | `python -m rag.cli "Why did we move from AWS to GCP?"`, or `--chat` for a conversation |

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
reached, `/ask` returns **503** with the reason in `detail`. The Next.js app at
`http://localhost:3000` may call the API from the browser; set `CORS_ORIGINS`
(comma-separated) to allow other origins.

`POST /ask` with `{"question": "Who argued against AWS?"}` starts a conversation.
Send the returned `conversation_id` with the next question so follow-ups keep context:

```json
{"question": "Why did they?", "conversation_id": "<id from the first reply>"}
```

The reply has `answer`, `citations` (source ids used in the answer), `timeline`
(`date`, `timestamp`, `fact`, `source_id`, `text`, oldest first), `cypher`,
`standalone_question` and `error` (set when the generated query was rejected).
`DELETE /conversations/{id}` clears a conversation (404 if it is not open).

Cypher queries must return `fact`, `timestamp`, `source_id` and, if available, `text`.

`graph/data_loader.py` stores every `timestamp` as a Neo4j DateTime, not a string,
and Decision nodes carry no timestamp of their own (use the relationship's).
Filter with `r.timestamp.year = 2023` or `r.timestamp >= datetime('2023-01-01T00:00:00Z')`.
The guard rewrites string filters such as `r.timestamp STARTS WITH '2023'`, which
would otherwise match nothing.

```bash
python -m pip install -r rag/requirements.txt
python -m pytest tests/test_rag_week1.py tests/test_rag_contract.py tests/test_rag_memory.py tests/test_rag_api.py tests/test_api_integration.py -v   # no Neo4j or LLM needed

# live check against the mock data (Neo4j running, loads data/mock first)
RUN_NEO4J_TESTS=1 python -m pytest tests/test_rag_contract.py -k live -v
```
