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

## Setup (Member-04)

1. Start Neo4j (`docker compose up -d` using `docker-compose.yml`, or the `docker run` command in root `README.md`).
2. Copy `.env.example` to `.env`.
3. Install dependencies and run tests:
   ```bash
   python -m pip install -r graph/requirements.txt
   python -m pytest -v
   ```
4. Apply constraints and indexes:
   ```bash
   python -m graph.schema_init
   ```
