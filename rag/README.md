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

```bash
python -m pip install -r rag/requirements.txt
python -m pytest tests/test_rag_week1.py -v   # no Neo4j or LLM needed
```
