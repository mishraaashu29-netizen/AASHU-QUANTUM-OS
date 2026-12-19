import pytest

from aashu_quantum.agents.council import analyze_market


def sample_candles(count=70):
    rows = []
    price = 100.0
    for i in range(count):
        price += 0.3
        rows.append({
            "timestamp": f"2026-01-01T00:{i:02d}:00+00:00" if i < 60 else f"2026-01-01T01:{i-60:02d}:00+00:00",
            "open": price - 0.1, "high": price + 0.5,
            "low": price - 0.5, "close": price,
        })
    return rows


def test_council_returns_five_agents_and_never_places_orders():
    result = analyze_market(sample_candles())
    assert len(result["agents"]) == 5
    assert result["mode"] == "RESEARCH_ONLY"
    assert result["live_orders_enabled"] is False
    assert result["paper_order_created"] is False
    assert result["decision"] in {"BUY", "SELL", "WAIT"}


def test_council_requires_sufficient_history():
    with pytest.raises(ValueError):
        analyze_market(sample_candles(20))


def test_council_rejects_bad_ohlc():
    rows = sample_candles()
    rows[10]["high"] = 1
    with pytest.raises(ValueError):
        analyze_market(rows)


def test_council_rejects_duplicate_timestamps():
    rows = sample_candles()
    rows[20]["timestamp"] = rows[19]["timestamp"]
    with pytest.raises(ValueError):
        analyze_market(rows)



def test_council_exposes_bounded_smc_history_for_charting():
    result = analyze_market(sample_candles(150))
    history = result["smc_history"]
    assert len(history) == 120
    assert history[0]["index"] == 0
    assert history[-1]["index"] == 119
    for item in history:
        assert isinstance(item["bos_bullish"], bool)
        assert isinstance(item["bos_bearish"], bool)
        assert isinstance(item["choch_bullish"], bool)
        assert isinstance(item["choch_bearish"], bool)
        assert isinstance(item["fvg_bullish"], bool)
        assert isinstance(item["fvg_bearish"], bool)
