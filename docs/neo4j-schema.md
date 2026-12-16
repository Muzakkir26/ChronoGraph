# ChronoGraph Neo4j Schema (Member-04 — Week 1)

Shared across **Member-01** (LangChain Cypher generation), **Member-03** (Llama 3 triple extraction), and **Member-04** (Neo4j storage, audit & testing).

## Graph Model

```mermaid
graph LR
  P[Person] -->|AUTHORED| M[Message]
  P -->|MADE| D[Decision]
  P -->|ADVOCATED_FOR / ARGUED_AGAINST| T[Technology]
  D -->|EVIDENCED_BY| M
  D -->|AFFECTS| T
  D -->|SUPERSEDES| D
  M -->|MENTIONS| T
  M -->|MENTIONS| P
```

## Node Labels & Properties

| Label | Unique Key | Required Properties | Optional Properties |
| --- | --- | --- | --- |
| `Person` | `id` | `id`, `name` | `role` |
| `Technology` | `id` | `id`, `name` | `category` |
| `Decision` | `id` | `id`, `summary`, `timestamp` (`datetime`) | `status` (`proposed`, `accepted`, `superseded`, `rejected`) |
| `Message` | `id` | `id`, `source` (`slack` \| `github` \| `jira`), `channel_or_repo`, `author`, `timestamp` (`datetime`), `text` | `url` |

## Allowed Relationships

| Relationship | Subject → Object | Properties | Notes |
| --- | --- | --- | --- |
| `AUTHORED` | `Person` → `Message` | `timestamp` | Authorship of Slack/GitHub/Jira message |
| `MADE` | `Person` → `Decision` | `timestamp` | Person who made or proposed a decision |
| `AFFECTS` | `Decision` → `Technology` | `action`, `timestamp` | `action` ∈ `{adopted, replaced, rejected, evaluated}` |
| `EVIDENCED_BY` | `Decision` → `Message` | — | Provenance link for UI citation highlighting |
| `SUPERSEDES` | `Decision` → `Decision` | `timestamp` | Chronological replacement of an older decision |
| `MENTIONS` | `Message` → `Person \| Technology` | — | Entity references inside a message |
| `ADVOCATED_FOR` | `Person` → `Technology` | `timestamp` | Person argued in favor of a technology |
| `ARGUED_AGAINST` | `Person` → `Technology` | `timestamp` | Person argued against a technology |

## Setup (Member-04)

1. Start Neo4j (`docker compose up -d` using `docker-compose.yml`, or the `docker run` command in root `README.md`).
2. Copy `.env.example` to `.env`.
3. Install dependencies and run offline tests:
   ```bat
   python -m pip install -r graph/requirements.txt
   pytest -v
   ```
4. Apply constraints and indexes & run live DB test:
   ```bat
   python -m graph.schema_init
   set RUN_NEO4J_TESTS=1
   pytest -v
   ```

## Member-04 Testing Results

### Test Environment

- Operating System: Windows
- Python: 3.14.7
- pytest: 9.2.0
- Neo4j: 5.26.35
- Neo4j Python Driver: 6.4.1
- Database execution: Docker

### Automated Test Coverage

| Test | Purpose |
| --- | --- |
| Example contract validation | Validates the supplied extraction contract |
| Naive timestamp rejection | Rejects timestamps without timezone information |
| UTC normalization | Converts timezone-offset timestamps to UTC |
| Invalid relation/action rejection | Rejects unknown relations and missing AFFECTS actions |
| Source provenance validation | Rejects triples linked to the wrong source message |
| Technology alias normalization | Normalizes technology identifiers |
| Relationship endpoint validation | Rejects invalid relationship directions |
| Schema validation | Checks expected constraints and indexes |
| Live Neo4j schema integration | Verifies schema application against Neo4j |

### Latest Verified Test Result

Command:

```bat
python -m pytest -v
```

Result:

```text
9 passed in 1.39s
```

All nine tests passed, including the live Neo4j schema integration test.

### Scope and Limitations

These tests validate the Week 1 contract, relationship rules, timestamp handling, provenance checks, and Neo4j schema setup.

They do not yet establish extraction accuracy on a representative real-world dataset or validate the complete GraphRAG retrieval pipeline.