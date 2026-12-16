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
| `chain.py` | `TemporalQAChain.ask(question)` → `QAResult` |
| `llm.py` | Ollama (Llama 3) or OpenAI (GPT-4o), chosen by `RAG_LLM_PROVIDER` |
| `cli.py` | `python -m rag.cli "Why did we move from AWS to GCP?"` |

Cypher queries must return `fact`, `timestamp`, `source_id` and, if available, `text`.

`graph/data_loader.py` stores every `timestamp` as a Neo4j DateTime, not a string,
and Decision nodes carry no timestamp of their own (use the relationship's).
Filter with `r.timestamp.year = 2023` or `r.timestamp >= datetime('2023-01-01T00:00:00Z')`.
The guard rewrites string filters such as `r.timestamp STARTS WITH '2023'`, which
would otherwise match nothing.

```bash
python -m pip install -r rag/requirements.txt
python -m pytest tests/test_rag_week1.py tests/test_rag_contract.py -v   # no Neo4j or LLM needed

# live check against the mock data (Neo4j running, loads data/mock first)
RUN_NEO4J_TESTS=1 python -m pytest tests/test_rag_contract.py -k live -v
```
