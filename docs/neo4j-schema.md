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

All relationships store `source_id` and `timestamp` for provenance and temporal tracking.

| Relationship | Subject → Object | Additional Properties | Notes |
| --- | --- | --- | --- |
| `AUTHORED` | `Person` → `Message` | None | Authorship of a source message |
| `MADE` | `Person` → `Decision` | None | Person who made or proposed a decision |
| `AFFECTS` | `Decision` → `Technology` | `action` | Action: adopted, replaced, rejected, or evaluated |
| `EVIDENCED_BY` | `Decision` → `Message` | None | Evidence supporting a decision |
| `SUPERSEDES` | `Decision` → `Decision` | None | Chronological replacement of an older decision |
| `MENTIONS` | `Message` → `Person` or `Technology` | None | Entity references inside a message |
| `ADVOCATED_FOR` | `Person` → `Technology` | None | Person argued in favor of a technology |
| `ARGUED_AGAINST` | `Person` → `Technology` | None | Person argued against a technology |

`source_id` references the originating Message node's `id`. It is stored as a relationship property, not as an additional graph relationship.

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
11 passed in 1.32s
```

All 11 tests passed, including relationship contract coverage, mock dataset validation, and live Neo4j schema integration.

## Mock Data Loading and Graph Audit

### Dataset Validation

The loader validates both mock datasets before writing records to Neo4j.

Verified results:

- Messages: 5
- Triples: 10
- Sources: GitHub, Jira, Slack
- Relationship types covered: 8

### Neo4j Import Results

Command:

```bat
python -m graph.data_loader
```

Verified output:

```text
DATA VALIDATION PASSED
Messages: 5
Triples: 10
NEO4J DATA LOADING COMPLETED
Total nodes: 12
Total relationships: 10
```

The loader was executed twice. Both executions returned 12 nodes and 10 relationships, demonstrating repeat-load idempotency for this mock dataset.

### Node Distribution

| Node Label | Count |
| --- | ---: |
| Decision | 3 |
| Message | 5 |
| Person | 2 |
| Technology | 2 |
| **Total** | **12** |

### Relationship Distribution

| Relationship | Count |
| --- | ---: |
| ADVOCATED_FOR | 1 |
| AFFECTS | 2 |
| ARGUED_AGAINST | 1 |
| AUTHORED | 1 |
| EVIDENCED_BY | 1 |
| MADE | 1 |
| MENTIONS | 2 |
| SUPERSEDES | 1 |
| **Total** | **10** |

### Provenance and Connectivity Audit

All 10 relationships successfully matched their source Message nodes using `source_id`.

Three Message nodes were found to have no direct graph connections:

- `github-arch-2025-02-18-001`
- `github-arch-2025-02-21-001`
- `slack-arch-2025-02-20-001`

Each was nevertheless referenced by one relationship through its `source_id` property.

This is a graph-connectivity limitation, not a missing provenance reference. The existing relationship contract remains unchanged.

## Scope and Limitations

The results above demonstrate successful validation and loading of synthetic mock records. They do not establish real-world extraction accuracy, production-scale performance, or complete GraphRAG retrieval correctness.