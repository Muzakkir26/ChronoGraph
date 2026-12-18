import json
from pathlib import Path

from graph.models import MessageRecord

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "mock_slack.json"


def test_mock_slack_dataset_matches_message_contract():
    raw_records = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    assert len(raw_records) >= 20

    seen_ids = set()
    timestamps = []

    for item in raw_records:
        record = MessageRecord.model_validate(item)
        assert record.source == "slack"
        assert record.id not in seen_ids
        seen_ids.add(record.id)
        timestamps.append(record.timestamp)

    assert timestamps == sorted(timestamps), "Mock Slack messages should be chronologically ordered"
