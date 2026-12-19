import pytest

import aashu_quantum.agents.multi_timeframe as multi


def candles(count=70):
    rows = []
    for index in range(count):
        rows.append({
            "timestamp": f"2026-01-01T{index // 60:02d}:{index % 60:02d}:00+00:00",
            "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0,
        })
    return rows


def council_report(decision):
    return {
        "decision": decision,
        "latest_price": 100.0,
        "consensus": {"buy_votes": 2 if decision == "BUY" else 0,
                      "sell_votes": 2 if decision == "SELL" else 0,
                      "directional_agents": 3, "reason": "test fixture"},
        "agents": [],
    }


def test_multi_timeframe_reports_aligned_decisions_without_orders(monkeypatch):
    monkeypatch.setattr(multi, "analyze_market", lambda data: council_report("BUY"))
    result = multi.analyze_multi_timeframe({"1m": candles(), "15m": candles()})
    assert result["alignment"] == "ALIGNED"
    assert result["decision"] == "BUY"
    assert set(result["timeframes"]) == {"1m", "15m"}
    assert result["live_verified"] is False
    assert result["live_orders_enabled"] is False
    assert result["paper_order_created"] is False


def test_multi_timeframe_withholds_decision_when_timeframes_conflict(monkeypatch):
    sequence = iter(["BUY", "SELL"])
    monkeypatch.setattr(multi, "analyze_market", lambda data: council_report(next(sequence)))
    result = multi.analyze_multi_timeframe({"5m": candles(), "1h": candles()})
    assert result["alignment"] == "CONFLICTED"
    assert result["decision"] == "WAIT"


def test_multi_timeframe_withholds_decision_when_one_frame_waits(monkeypatch):
    sequence = iter(["BUY", "WAIT"])
    monkeypatch.setattr(multi, "analyze_market", lambda data: council_report(next(sequence)))
    result = multi.analyze_multi_timeframe({"1m": candles(), "4h": candles()})
    assert result["alignment"] == "PARTIAL"
    assert result["decision"] == "WAIT"


def test_multi_timeframe_requires_two_to_six_supported_frames():
    with pytest.raises(ValueError):
        multi.analyze_multi_timeframe({"1m": candles()})
    with pytest.raises(ValueError):
        multi.analyze_multi_timeframe({f"{index}m": candles() for index in range(7)})


def test_multi_timeframe_rejects_unknown_names_and_bad_candles():
    with pytest.raises(ValueError):
        multi.analyze_multi_timeframe({"2m": candles(), "5m": candles()})
    with pytest.raises(ValueError):
        multi.analyze_multi_timeframe({"1m": candles(20), "5m": candles()})
