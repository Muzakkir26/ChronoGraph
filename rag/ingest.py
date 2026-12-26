"""Fill the graph the RAG engine reads: cleaned messages -> triples -> Neo4j.

    python -m rag.ingest              extract with Llama 3 if Ollama is up, else with rules
    python -m rag.ingest --no-llm     always use the rule-based extractor
    python -m rag.ingest --dry-run    extract and validate only; Neo4j is not needed

Extraction is done by extraction/triple_extractor.py, checking by
extraction/validator.py and writing by graph/data_loader.py; this module connects
them. Triples naming people, technologies or decisions that their message does not
support are dropped and reported, so they never reach the graph. Loading is repeatable: the
relationships that came from a message are replaced each time it is loaded, so
switching between the rules and Llama 3 never leaves a mix of both.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Optional

from pydantic import ValidationError

from extraction.llm_client import OllamaClient
from extraction.triple_extractor import extract_triples_for_message
from extraction.validator import validate_extraction_record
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


@dataclass(frozen=True)
class RejectedTriple:
    message_id: str
    reason: str


def _check(result: dict[str, Any]) -> tuple[ExtractionRecord, list[RejectedTriple]]:
    """Keep the triples their own message supports; report the others."""
    report = validate_extraction_record(result)
    record = ExtractionRecord.model_validate(report["record"])
    return record, [RejectedTriple(record.message.id, r["reason"]) for r in report["rejected"]]


def extract_record(
    message: dict[str, Any], client: Optional[OllamaClient], use_llm: bool
) -> tuple[ExtractionRecord, str, list[RejectedTriple]]:
    """One message's checked record, the extraction mode used and what was rejected.

    The rules take over when nothing usable is left of the LLM's reply.
    """
    rejected: list[RejectedTriple] = []
    if use_llm:
        try:
            result = extract_triples_for_message(message, llm_client=client, use_llm=True)
            record, rejected = _check(result)
            if record.triples or not rejected:
                return record, result["extraction_mode"], rejected
        except ValidationError as exc:
            # The extractor refuses the whole reply when one triple cites another message.
            rejected = [RejectedTriple(str(message.get("id")), exc.errors()[0]["msg"])]
    # An invalid message (not an invalid reply) raises here, as it should.
    result = extract_triples_for_message(message, llm_client=client, use_llm=False)
    record, rule_rejected = _check(result)
    return record, result["extraction_mode"], rejected + rule_rejected


def extract_records(
    messages: Iterable[dict[str, Any]],
    client: Optional[OllamaClient] = None,
    use_llm: bool = True,
) -> tuple[list[ExtractionRecord], Counter, list[RejectedTriple]]:
    """Checked records, how many messages each extraction mode handled, and rejections."""
    if use_llm:
        client = client or OllamaClient()
        # Asked once here, so an offline Ollama does not cost a timeout per message.
        use_llm = client.is_available()
    records: list[ExtractionRecord] = []
    modes: Counter = Counter()
    rejected: list[RejectedTriple] = []
    for message in messages:
        record, mode, dropped = extract_record(message, client, use_llm)
        records.append(record)
        modes[mode] += 1
        rejected.extend(dropped)
    return records, modes, rejected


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
    records, modes, rejected = extract_records(read_messages(args.messages), use_llm=not args.no_llm)
    relations = Counter(t.relation for r in records for t in r.triples)
    print(f"Messages: {len(records)} ({', '.join(f'{n} {mode}' for mode, n in modes.items())})")
    print(f"Triples: {sum(relations.values())}")
    for relation, count in relations.most_common():
        print(f"  {relation}: {count}")
    print(f"Rejected: {len(rejected)}")
    for item in rejected:
        print(f"  {item.message_id}: {item.reason}")
    if args.dry_run:
        print("Dry run: nothing written.")
        return 0
    print(f"Loaded {load_records(records, settings)} messages into {settings.neo4j_uri}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
