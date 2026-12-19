from datetime import datetime, timedelta, timezone

import pytest

from aashu_quantum.data.resample import aggregate_candles


def rows(start="2026-12-19T09:15:00+00:00", count=10, cadence=60):
    origin = datetime.fromisoformat(start)
    return [
        {
            "timestamp": (origin + timedelta(seconds=index * cadence)).isoformat(),
            "open": 100 + index,
            "high": 103 + index,
            "low": 98 + index,
            "close": 102 + index,
            "volume": 5,
        }
        for index in range(count)
    ]


def test_five_minute_aggregation_preserves_ohlcv_and_volume():
    result = aggregate_candles(rows(), 300)
    assert result["source_cadence_seconds"] == 60
    assert result["output_count"] == 2
    first, second = result["candles"]
    assert first == {
        "timestamp": "2026-12-19T09:15:00Z",
        "open": 100.0,
        "high": 107.0,
        "low": 98.0,
        "close": 106.0,
        "volume": 25.0,
    }
    assert second["open"] == 105.0
    assert second["close"] == 111.0
    assert second["volume"] == 25.0
    assert result["live_verified"] is False


def test_incomplete_leading_and_trailing_buckets_are_not_fabricated():
    data = rows(start="2026-12-19T09:16:00+00:00", count=10)
    result = aggregate_candles(data, 300)
    assert result["output_count"] == 1
    assert result["dropped_incomplete_buckets"] == 2


def test_irregular_source_cadence_is_rejected():
    data = rows()
    data[4]["timestamp"] = "2026-12-19T09:19:30+00:00"
    with pytest.raises(ValueError, match="constant cadence"):
        aggregate_candles(data, 300)


def test_source_cadence_must_divide_target_interval():
    with pytest.raises(ValueError, match="divide"):
        aggregate_candles(rows(cadence=90), 300)


def test_one_candle_cannot_establish_source_cadence():
    with pytest.raises(ValueError, match="at least two"):
        aggregate_candles(rows(count=1), 300)


def test_unsupported_and_boolean_intervals_are_rejected():
    with pytest.raises(ValueError, match="unsupported"):
        aggregate_candles(rows(), 120)
    with pytest.raises(ValueError, match="integer"):
        aggregate_candles(rows(), True)


def test_mixed_volume_presence_is_rejected_instead_of_silently_dropped():
    data = rows()
    del data[3]["volume"]
    with pytest.raises(ValueError, match="volume must be present"):
        aggregate_candles(data, 300)


def test_timezone_offsets_are_normalized_to_utc_bucket_boundaries():
    data = rows(start="2026-12-19T14:45:00+05:30", count=10)
    result = aggregate_candles(data, 300)
    assert result["candles"][0]["timestamp"] == "2026-12-19T09:15:00Z"
    assert result["output_count"] == 2
