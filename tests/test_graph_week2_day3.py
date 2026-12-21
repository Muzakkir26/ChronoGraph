
"""Week 2 Day 3 tests for temporal integrity and UTC normalization."""

from datetime import datetime

import pytest

from graph.models import parse_utc_timestamp


def test_parses_z_timestamp_as_utc():
    result = parse_utc_timestamp("2025-02-18T10:30:00Z")

    assert result.isoformat() == "2025-02-18T10:30:00+00:00"
    assert result.utcoffset().total_seconds() == 0


def test_converts_datetime_offset_to_utc():
    value = datetime.fromisoformat("2025-02-18T10:30:00+05:30")

    result = parse_utc_timestamp(value)

    assert result.isoformat() == "2025-02-18T05:00:00+00:00"


def test_rejects_naive_datetime_object():
    value = datetime(2025, 2, 18, 10, 30, 0)

    with pytest.raises(ValueError, match="timezone"):
        parse_utc_timestamp(value)


def test_rejects_empty_timestamp():
    with pytest.raises(ValueError, match="non-empty"):
        parse_utc_timestamp("")


def test_rejects_invalid_timestamp_format():
    with pytest.raises(ValueError):
        parse_utc_timestamp("not-a-valid-timestamp")
