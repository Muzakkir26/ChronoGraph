"""Fill the graph the RAG engine reads: cleaned messages -> triples -> Neo4j.

    python -m rag.ingest              extract with Llama 3 if Ollama is up, else with rules
    python -m rag.ingest --no-llm     always use the rule-based extractor
    python -m rag.ingest --dry-run    extract and validate only; Neo4j is not needed

Extraction is done by extraction/triple_extractor.py and writing by
graph/data_loader.py; this module connects them. Loading is repeatable: the
relationships that came from a message are replaced each time it is loaded, so
switching between the rules and Llama 3 never leaves a mix of both.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Optional

from extraction.llm_client import OllamaClient
from extraction.triple_extractor import extract_triples_for_message
from graph.models import ExtractionRecord
from rag.config import RagSettings

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MESSAGES = ROOT / "ingestion" / "data" / "cleaned_messages.json"
SCHEMA_FILE = ROOT / "graph" / "schema.cypher"

CLEAR_MESSAGE_FACTS = "MATCH ()-[r]->() WHERE r.source_id = $source_id DELETE r"


def read_messages(path: Path = DEFAULT_MESSAGES) -> list[dict[str, Any]]:
    messages = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(messages, list):
        raise ValueError(f"Expected a JSON array in {path.name}")
    return messages


def extract_records(
    messages: Iterable[dict[str, Any]],
    client: Optional[OllamaClient] = None,
    use_llm: bool = True,
) -> tuple[list[ExtractionRecord], Counter]:
    """Validated records, and how many messages each extraction mode handled."""
    if use_llm:
        client = client or OllamaClient()
        # Asked once here, so an offline Ollama does not cost a timeout per message.
        use_llm = client.is_available()
    records: list[ExtractionRecord] = []
    modes: Counter = Counter()
    for message in messages:
        result = extract_triples_for_message(message, llm_client=client, use_llm=use_llm)
        modes[result.pop("extraction_mode")] += 1
        records.append(ExtractionRecord.model_validate(result))
    return records, modes


def replace_record(tx: Any, record: ExtractionRecord) -> None:
    """Write one record, dropping the relationships an earlier load took from its message."""
    from graph.data_loader import write_record

    tx.run(CLEAR_MESSAGE_FACTS, source_id=record.message.id).consume()
    write_record(tx, record)


def load_records(records: Iterable[ExtractionRecord], settings: RagSettings) -> int:
    """Load records into Neo4j, one transaction per message. Returns how many were written."""
    from neo4j import GraphDatabase

    from graph.schema_init import load_cypher_statements

    written = 0
    with GraphDatabase.driver(
        settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
    ) as driver:
        with driver.session() as session:
            for statement in load_cypher_statements(SCHEMA_FILE):
                session.run(statement).consume()
            for record in records:
                session.execute_write(replace_record, record)
                written += 1
    return written


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m rag.ingest", description="Load messages into the graph.")
    parser.add_argument("--messages", type=Path, default=DEFAULT_MESSAGES, help="cleaned messages (JSON array)")
    parser.add_argument("--no-llm", action="store_true", help="use the rule-based extractor only")
    parser.add_argument("--dry-run", action="store_true", help="extract and validate, but do not write")
    args = parser.parse_args(argv)

    settings = RagSettings.from_env()
    records, modes = extract_records(read_messages(args.messages), use_llm=not args.no_llm)
    relations = Counter(t.relation for r in records for t in r.triples)
    print(f"Messages: {len(records)} ({', '.join(f'{n} {mode}' for mode, n in modes.items())})")
    print(f"Triples: {sum(relations.values())}")
    for relation, count in relations.most_common():
        print(f"  {relation}: {count}")
    if args.dry_run:
        print("Dry run: nothing written.")
        return 0
    print(f"Loaded {load_records(records, settings)} messages into {settings.neo4j_uri}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
