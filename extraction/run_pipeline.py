"""Batch extraction runner: turns cleaned messages into Neo4j-ready validated ExtractionRecords."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from extraction.llm_client import OllamaClient
from extraction.triple_extractor import extract_triples_for_message
from extraction.validator import validate_extraction_record

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT_PATH = ROOT / "ingestion" / "data" / "cleaned_messages.json"
DEFAULT_OUTPUT_PATH = Path(__file__).resolve().parent / "data" / "extracted_triples.json"


def run_extraction_pipeline(
    input_path: Path = DEFAULT_INPUT_PATH,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    use_llm: bool = True,
    llm_client: OllamaClient | None = None,
) -> dict[str, Any]:
    """Extracts and validates triples for all cleaned messages and exports a JSON array."""
    if not input_path.exists():
        raise FileNotFoundError(f"Cleaned dataset not found: {input_path}")

    messages = json.loads(input_path.read_text(encoding="utf-8"))
    if not isinstance(messages, list):
        raise ValueError("Input cleaned messages file must contain a JSON array")

    client = llm_client or OllamaClient()
    llm_ready = bool(use_llm and client.is_available())

    verified_records: list[dict[str, Any]] = []
    total_triples = 0
    rejected_triples = 0

    for msg in messages:
        extracted = extract_triples_for_message(msg, llm_client=client, use_llm=llm_ready)
        report = validate_extraction_record(extracted)

        verified_records.append(report["record"])
        total_triples += report["kept_count"]
        rejected_triples += report["rejected_count"]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(verified_records, indent=2) + "\n", encoding="utf-8")

    summary = {
        "total_messages": len(verified_records),
        "total_triples": total_triples,
        "rejected_triples": rejected_triples,
        "llm_used": llm_ready,
        "output_path": str(output_path),
    }
    print(
        f"[Extraction Pipeline] Messages: {summary['total_messages']} | "
        f"Verified Triples: {summary['total_triples']} | "
        f"Rejected Hallucinations: {summary['rejected_triples']}"
    )
    return summary


if __name__ == "__main__":
    run_extraction_pipeline()
