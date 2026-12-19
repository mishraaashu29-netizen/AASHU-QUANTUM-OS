from datetime import datetime, timezone, timedelta
import pytest
from aashu_quantum.data.adapters import normalize_records, source_status, unavailable_provider_status


def rows():
    return [{"timestamp":"2026-12-19T09:15:00+00:00", "open":100, "high":105, "low":98, "close":103, "volume":12}]


def test_normalized_data_keeps_unverified_provenance():
    result = normalize_records(rows(), source="test-fixture")
    assert result["status"] == "DATA_AVAILABLE"
    assert result["live_verified"] is False
    assert result["data_kind"] == "UNVERIFIED_PROVIDER_SNAPSHOT"


def test_invalid_provider_data_rejected():
    bad = rows(); bad[0]["high"] = 90
    with pytest.raises(ValueError): normalize_records(bad, source="test")


def test_source_status_marks_fresh_but_not_live_verified():
    stamp = "2026-12-19T09:15:00+00:00"
    result = source_status(source="csv", data_kind="HISTORICAL", last_timestamp=stamp, max_age_seconds=120, now=datetime(2026,12,19,9,16,tzinfo=timezone.utc))
    assert result["status"] == "FRESH_UNVERIFIED"
    assert result["live_verified"] is False


def test_source_status_marks_stale_and_future():
    now = datetime(2026,12,19,9,16,tzinfo=timezone.utc)
    assert source_status(source="x", data_kind="x", last_timestamp="2026-12-19T09:00:00+00:00", max_age_seconds=60, now=now)["status"] == "STALE"
    assert source_status(source="x", data_kind="x", last_timestamp="2026-12-19T09:17:00+00:00", max_age_seconds=60, now=now)["status"] == "FUTURE_TIMESTAMP"


def test_unconfigured_provider_has_no_fabricated_candles():
    result = unavailable_provider_status("example")
    assert result["status"] == "NOT_CONFIGURED"
    assert result["candles"] == []
    assert result["live_verified"] is False
