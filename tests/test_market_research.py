import pytest

from aashu_quantum.features.indicators import atr, ema, rsi
from aashu_quantum.research.smc import analyze_smc


def test_ema_is_aligned_and_uses_only_available_history():
    assert ema([1, 2, 3, 4, 5], 3) == [None, None, 2.0, 3.0, 4.0]


def test_rsi_rising_series_reaches_100_after_warmup():
    values = rsi([1, 2, 3, 4, 5], period=2)
    assert values[:2] == [None, None]
    assert values[2:] == [100.0, 100.0, 100.0]


def test_atr_uses_true_range_and_wilder_smoothing():
    candles = [
        {"high": 11, "low": 9, "close": 10},
        {"high": 13, "low": 10, "close": 12},
        {"high": 14, "low": 11, "close": 13},
    ]
    values = atr(candles, period=2)
    assert values[0] is None
    assert values[1] == 2.5
    assert values[2] == 2.75


def test_smc_bos_uses_previous_candles_only():
    candles = [
        {"open": 10, "high": 11, "low": 9, "close": 10},
        {"open": 10, "high": 12, "low": 9, "close": 11},
        {"open": 11, "high": 12, "low": 10, "close": 11},
        {"open": 12, "high": 14, "low": 11, "close": 13},
    ]
    result = analyze_smc(candles, lookback=2)
    assert result[2]["bos_bullish"] is False
    assert result[3]["bos_bullish"] is True
    assert result[3]["trend_state"] == "BULLISH"


def test_smc_rejects_invalid_ohlc():
    with pytest.raises(ValueError):
        analyze_smc([{"open": 10, "high": 8, "low": 9, "close": 10}])


def test_smc_flags_three_candle_bullish_fvg():
    candles = [
        {"open": 10, "high": 11, "low": 9, "close": 10},
        {"open": 12, "high": 14, "low": 12, "close": 13},
        {"open": 13, "high": 15, "low": 12, "close": 14},
    ]
    assert analyze_smc(candles, lookback=2)[2]["fvg_bullish"] is True
