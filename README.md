# ChronoGraph

**Temporal GraphRAG for engineering history.**

Ask a question about how a system changed over time and get a dated, cited answer.

> *"Why did we move from AWS to GCP in 2023, and what were the main concerns?"*

ChronoGraph reads old Slack messages, Git pull requests and Jira tickets, builds a knowledge graph with a date on every fact, and answers questions about who changed what, when and why. Each answer cites the messages it came from.

---

## Why not normal RAG?

Normal RAG splits documents into chunks, stores them in a vector database and returns the chunks that look most like the question. It handles "what is X?" questions well. It handles "how did X change over time, and who pushed for it?" badly, because:

- the chunks come back out of order, so the timeline is lost
- the links between people, tools and decisions are lost

ChronoGraph stores facts as a **graph** (people → technologies → decisions), keeps a **timestamp** on every node and edge, and reads the graph in date order before writing the answer.

---

## How it works

```
 Slack / GitHub / Jira (mock data)
            │
            ▼
 1. Ingestion (Python + Airflow)      collect and clean messages
            │
            ▼
 2. Graph extraction (LlamaIndex      turn each message into triples
    + local Llama 3 via Ollama)       (Person)-[ADVOCATED_FOR]->(Tech)
            │
            ▼
 3. Graph database (Neo4j)            store nodes and edges, each with a date
            │
            ▼
 4. Temporal RAG engine (LangChain)   question → Cypher query → subgraph
                                      → sort by date → cited answer
            │
            ▼
 5. Web app (Next.js + Tailwind)      chat, graph/timeline view, citations
```

**Example triple**

```
(Engineer_A:Person)-[:ARGUED_AGAINST {date: "2023-03-14", source: "slack:msg_1042"}]->(AWS:Technology)
```

---

## Tech stack

| Layer | Tools |
|---|---|
| Ingestion | Python, Apache Airflow |
| Extraction | LlamaIndex, Llama 3 (Ollama) |
| Graph DB | Neo4j, Cypher |
| RAG engine | LangChain, GPT-4o or a local LLM |
| API | FastAPI |
| Frontend | Next.js, Tailwind CSS, React Flow / vis.js |

---

## Project structure

```
ChronoGraph/
├── ingestion/     # Airflow DAGs, mock Slack/GitHub/Jira data
├── extraction/    # LLM prompts and triple extraction
├── graph/         # Neo4j schema, loaders, Cypher queries
├── rag/           # question → Cypher → answer, summaries
├── api/           # FastAPI backend
├── frontend/      # Next.js chat UI + graph view
└── tests/
```

---

## Getting started

**Requirements:** Python 3.11+, Node.js 20+, Docker, Ollama

```bash
git clone https://github.com/Muzakkir26/ChronoGraph.git
cd ChronoGraph

# Neo4j
docker run -d --name neo4j -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password neo4j:5

# Local LLM
ollama pull llama3

# Environment
cp .env.example .env
```

Setup steps for each module will be added as the modules are built.

---

## Branches

| Branch | Area |
|---|---|
| `main` | Stable, reviewed code |
| `Member-01` | RAG engine, integration, reviews |
| `Member-02` | Frontend (chat UI, graph view, citations) |
| `Member-03` | Ingestion and graph extraction |
| `Member-04` | Neo4j graph, testing and docs |

Work on your own branch, then open a pull request into `main`.

---

## Roadmap

- [ ] Week 1: mock data, Airflow DAGs, triple extraction prompts, chat UI scaffold
- [ ] Week 2: Neo4j with timestamped nodes and edges, graph visualization
- [ ] Week 3: natural language → Cypher retrieval, citation highlighting
- [ ] Week 4: community summarization, follow-up questions, polish
