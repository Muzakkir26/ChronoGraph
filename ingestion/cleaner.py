"""Loads, cleans, deduplicates, validates, and sorts mock Slack, GitHub, and Jira records."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from graph.models import MessageRecord

DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data"
SOURCE_FILES = ("mock_slack.json", "mock_github.json", "mock_jira.json")


def clean_text(raw_text: str) -> str:
    """Strips invisible characters and collapses excess whitespace."""
    cleaned = raw_text.replace("\u200b", "").replace("\ufeff", "")
    return re.sub(r"\s+", " ", cleaned).strip()


def load_json_records(file_path: Path) -> list[dict[str, Any]]:
    """Reads a JSON list of raw message objects from disk."""
    if not file_path.exists():
        return []
    data = json.loads(file_path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON array in {file_path.name}")
    return data


def clean_and_validate_records(raw_records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """Cleans text, validates against MessageRecord, deduplicates by ID, and sorts by UTC time."""
    validated: list[MessageRecord] = []
    seen_ids: set[str] = set()
    errors: list[str] = []

    for index, raw in enumerate(raw_records):
        if not isinstance(raw, dict):
            errors.append(f"Record #{index}: expected object")
            continue

        candidate = dict(raw)
        if isinstance(candidate.get("text"), str):
            candidate["text"] = clean_text(candidate["text"])
        if isinstance(candidate.get("channel_or_repo"), str):
            candidate["channel_or_repo"] = clean_text(candidate["channel_or_repo"])

        try:
            record = MessageRecord.model_validate(candidate)
        except ValidationError as exc:
            errors.append(f"Record #{index} ({candidate.get('id', 'unknown')}): {exc.errors()[0]['msg']}")
            continue

        if record.id in seen_ids:
            continue

        seen_ids.add(record.id)
        validated.append(record)

    validated.sort(key=lambda r: r.timestamp)

    serialized = [
        {
            "id": r.id,
            "source": r.source,
            "channel_or_repo": r.channel_or_repo,
            "author": r.author,
            "timestamp": r.timestamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "text": r.text,
            "url": r.url,
        }
        for r in validated
    ]
    return serialized, errors


def run_cleaning_pipeline(
    data_dir: Path = DEFAULT_DATA_DIR,
    output_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Merges all source feeds into one chronologically ordered, contract-valid dataset."""
    combined_raw: list[dict[str, Any]] = []
    for filename in SOURCE_FILES:
        combined_raw.extend(load_json_records(data_dir / filename))

    cleaned_records, errors = clean_and_validate_records(combined_raw)
    if errors:
        for err in errors:
            print(f"[Cleaner Warning] {err}")

    target_path = output_path or (data_dir / "cleaned_messages.json")
    target_path.write_text(json.dumps(cleaned_records, indent=2) + "\n", encoding="utf-8")
    print(f"[Cleaner] Saved {len(cleaned_records)} clean records to {target_path.name}")
    return cleaned_records


if __name__ == "__main__":
    run_cleaning_pipeline()
