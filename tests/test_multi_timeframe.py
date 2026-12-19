import pytest

from aashu_quantum.agents.multi_timeframe import analyze_multi_timeframe


def rising_candles(count=70, start=100.0):
    rows = []
    price = start
    for index in range(count):
        price += 0.3
        rows.append({
            "timestamp": f"2026-01-01T{index // 60:02d}:{index % 60:02d}:00+00:00",
            "open": price - 0.1,
            "high": price + 0.5,
            "low": price - 0.5,
            "close": price,
        })
    return rows


def falling_candles(count=70, start=150.0):
    rows = []
    price = start
    for index in range(count):
        price -= 0.3
        rows.append({
            "timestamp": f"2026-01-01T{index // 60:02d}:{index % 60:02d}:00+00:00",
            "open": price + 0.1,
            "high": price + 0.5,
            "low": price - 0.5,
            "close": price,
        })
    return rows


def test_multi_timeframe_reports_aligned_decisions_without_orders():
    result = analyze_multi_timeframe({"1m": rising_candles(), "15m": rising_candles()})
    assert result["alignment"] == "ALIGNED"
    assert result["decision"] == "BUY"
    assert set(result["timeframes"]) == {"1m", "15m"}
    assert result["live_verified"] is False
    assert result["live_orders_enabled"] is False
    assert result["paper_order_created"] is False


def test_multi_timeframe_withholds_decision_when_timeframes_conflict():
    result = analyze_multi_timeframe({"5m": rising_candles(), "1h": falling_candles()})
    assert result["alignment"] == "CONFLICTED"
    assert result["decision"] == "WAIT"


def test_multi_timeframe_requires_two_to_six_supported_frames():
    with pytest.raises(ValueError):
        analyze_multi_timeframe({"1m": rising_candles()})
    with pytest.raises(ValueError):
        analyze_multi_timeframe({f"{index}m": rising_candles() for index in range(7)})


def test_multi_timeframe_rejects_unknown_names_and_bad_candles():
    with pytest.raises(ValueError):
        analyze_multi_timeframe({"2m": rising_candles(), "5m": rising_candles()})
    with pytest.raises(ValueError):
        analyze_multi_timeframe({"1m": rising_candles(20), "5m": rising_candles()})
