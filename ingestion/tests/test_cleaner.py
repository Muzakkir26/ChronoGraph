import json
from pathlib import Path

from graph.models import MessageRecord
from ingestion.cleaner import clean_and_validate_records, clean_text, run_cleaning_pipeline


def test_clean_text_normalizes_whitespace_and_zero_width_chars():
    assert clean_text("  AWS\u200b   costs  \n jumped   42%  ") == "AWS costs jumped 42%"


def test_clean_and_validate_deduplicates_sorts_and_rejects_bad_rows():
    raw = [
        {
            "id": "slack-2",
            "source": "slack",
            "channel_or_repo": " #infra ",
            "author": "Rohan",
            "timestamp": "2023-06-01T10:00:00Z",
            "text": "  Second   message  ",
        },
        {
            "id": "slack-1",
            "source": "slack",
            "channel_or_repo": "#infra",
            "author": "Ananya",
            "timestamp": "2023-01-10T08:00:00Z",
            "text": "First message",
        },
        {
            "id": "slack-1",
            "source": "slack",
            "channel_or_repo": "#infra",
            "author": "Ananya",
            "timestamp": "2023-01-10T08:00:00Z",
            "text": "Duplicate message",
        },
        {
            "id": "bad-naive-ts",
            "source": "jira",
            "channel_or_repo": "OPS-1",
            "author": "priya",
            "timestamp": "2023-03-01T09:00:00",
            "text": "Missing timezone should fail",
        },
    ]

    cleaned, errors = clean_and_validate_records(raw)
    assert len(cleaned) == 2
    assert len(errors) == 1
    assert [r["id"] for r in cleaned] == ["slack-1", "slack-2"]
    assert cleaned[1]["text"] == "Second message"
    assert cleaned[1]["channel_or_repo"] == "#infra"


def test_run_cleaning_pipeline_merges_all_three_mock_sources(tmp_path: Path):
    out_file = tmp_path / "cleaned_messages.json"
    records = run_cleaning_pipeline(output_path=out_file)

    assert len(records) == 51
    assert out_file.exists()

    loaded = json.loads(out_file.read_text(encoding="utf-8"))
    sources = {r["source"] for r in loaded}
    assert sources == {"slack", "github", "jira"}

    timestamps = [MessageRecord.model_validate(r).timestamp for r in loaded]
    assert timestamps == sorted(timestamps)
