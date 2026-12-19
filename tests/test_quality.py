import pytest

from aashu_quantum.data.quality import validate_candles


def candle(timestamp="2026-12-19T09:15:00+05:30", **overrides):
    row = {"timestamp": timestamp, "open": 100, "high": 105,
           "low": 98, "close": 103, "volume": 12}
    row.update(overrides)
    return row


def test_valid_candle_is_normalized():
    result = validate_candles([candle()])
    assert result["valid"] is True
    assert result["count"] == 1
    assert result["candles"][0]["close"] == 103.0


@pytest.mark.parametrize("row", [[], [None], [candle(high=90)], [candle(volume=-1)],
                                  [candle(open=float("nan"))]])
def test_invalid_candles_fail_closed(row):
    with pytest.raises(ValueError):
        validate_candles(row)


def test_timestamps_must_be_strictly_increasing():
    with pytest.raises(ValueError, match="strictly increasing"):
        validate_candles([candle(), candle()])


def test_timezone_is_required():
    with pytest.raises(ValueError, match="timezone"):
        validate_candles([candle(timestamp="2026-12-19T09:15:00")])


def test_empty_input_is_rejected():
    with pytest.raises(ValueError, match="at least one"):
        validate_candles([])
