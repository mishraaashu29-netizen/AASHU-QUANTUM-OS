from datetime import datetime, timedelta, timezone

from aashu_quantum.research.multi_timeframe_report import analyze_verified_multi_timeframe
from aashu_quantum.research.smc_structure import analyze_smc_structure


def candles(count=70, trend=0.2):
    start = datetime(2026, 12, 1, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    result = []
    for i in range(count):
        close = 100 + trend * i + (i % 6) * 0.3
        result.append({
            "timestamp": (start + timedelta(minutes=i * 5)).isoformat(),
            "open": close - 0.1, "high": close + 0.8,
            "low": close - 0.8, "close": close, "volume": 1000 + i,
        })
    return result


def test_multi_timeframe_requires_all_three_frames():
    report = analyze_verified_multi_timeframe({"5m": candles(), "15m": candles()})
    assert report["decision"] == "WAIT"
    assert report["status"] == "INCOMPLETE_TIMEFRAMES"
    assert report["missing_timeframes"] == ["1h"]
    assert report["live_orders_enabled"] is False


def test_multi_timeframe_report_is_conservative_and_never_fabricates_entry():
    report = analyze_verified_multi_timeframe({
        "5m": candles(trend=0.2),
        "15m": candles(trend=0.2),
        "1h": candles(trend=-0.2),
    })
    assert report["decision"] == "WAIT"
    assert report["alignment"] == "NO_FULL_CONFLUENCE"
    assert set(report["timeframes"]) == {"5m", "15m", "1h"}
    assert report["entry"] is None
    assert report["stop_loss"] is None
    assert report["targets"] == []
    assert report["confidence"] is None
    assert report["live_orders_enabled"] is False


def test_smc_structure_reports_insufficient_history_safely():
    report = analyze_smc_structure(candles(count=5))
    assert report["status"] == "INSUFFICIENT_DATA"
    assert report["structure"] == "UNKNOWN"
    assert report["bos"] is None
    assert report["fvg"] is None


def test_multi_timeframe_returns_wait_when_any_frame_is_empty():
    report = analyze_verified_multi_timeframe({
        "5m": candles(), "15m": [], "1h": candles(),
    })
    assert report["decision"] == "WAIT"
    assert report["status"] == "INCOMPLETE_TIMEFRAMES"
    assert report["missing_timeframes"] == ["15m"]
    assert report["candle_counts"]["15m"] == 0
