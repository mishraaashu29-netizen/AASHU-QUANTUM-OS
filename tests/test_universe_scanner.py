import pytest

from aashu_quantum.research.universe_scanner import scan_symbol, scan_universe


def candles(closes, volume=100.0):
    rows = []
    for index, close in enumerate(closes):
        rows.append({
            "open": close - 0.2,
            "high": close + 0.5,
            "low": close - 0.5,
            "close": close,
            "volume": volume,
        })
    return rows


def test_insufficient_history_fails_closed_to_wait():
    result = scan_symbol("nifty", candles([100 + i for i in range(20)]))
    assert result.symbol == "NIFTY"
    assert result.status == "WAIT"
    assert result.score == 0
    assert result.ema20 is None


def test_uptrend_is_ranked_as_bullish_candidate():
    result = scan_symbol("RELIANCE", candles([100 + i * 0.8 for i in range(70)], 200))
    assert result.status == "BULLISH_CANDIDATE"
    assert result.ema20 > result.ema50
    assert result.atr14 > 0


def test_bad_candle_is_rejected():
    rows = candles([100 + i for i in range(60)])
    rows[-1]["high"] = 1
    with pytest.raises(ValueError, match="invalid high"):
        scan_symbol("BAD", rows)


def test_universe_scan_isolates_bad_symbol_and_reports_summary():
    valid = candles([100 + i * 0.8 for i in range(70)], 200)
    invalid = candles([100 + i for i in range(60)])
    invalid[4]["volume"] = float("nan")
    report = scan_universe({"GOOD": valid, "BROKEN": invalid, "SHORT": candles([100] * 10)})
    assert report["summary"] == {
        "scanned": 3, "valid": 2, "rejected": 1,
        "bullish_candidates": 1, "bearish_candidates": 0, "wait": 1,
    }
    assert report["rejected"][0]["symbol"] == "BROKEN"
    assert report["mode"] == "RESEARCH_ONLY"
