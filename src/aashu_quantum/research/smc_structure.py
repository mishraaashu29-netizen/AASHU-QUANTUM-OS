"""Rule-based swing structure and fair-value-gap observations.

These are descriptive OHLC heuristics, not institutional order-flow data.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from aashu_quantum.data.quality import validate_candles


def analyze_smc_structure(candles: Sequence[Mapping[str, Any]], *, swing: int = 2) -> dict[str, Any]:
    rows = validate_candles(candles)["candles"]
    if swing < 1 or len(rows) < swing * 2 + 5:
        return {"status": "INSUFFICIENT_DATA", "structure": "UNKNOWN",
                "bos": None, "choch": None, "fvg": None,
                "reason": "Swing structure के लिए candles कम हैं।"}
    highs = [float(row["high"]) for row in rows]
    lows = [float(row["low"]) for row in rows]
    pivots_high: list[tuple[int, float]] = []
    pivots_low: list[tuple[int, float]] = []
    for i in range(swing, len(rows) - swing):
        if highs[i] > max(highs[i-swing:i]) and highs[i] >= max(highs[i+1:i+swing+1]):
            pivots_high.append((i, highs[i]))
        if lows[i] < min(lows[i-swing:i]) and lows[i] <= min(lows[i+1:i+swing+1]):
            pivots_low.append((i, lows[i]))
    if len(pivots_high) < 2 or len(pivots_low) < 2:
        return {"status": "INSUFFICIENT_SWINGS", "structure": "UNKNOWN",
                "bos": None, "choch": None, "fvg": None,
                "reason": "दोनों तरफ पर्याप्त confirmed swing points नहीं मिले।"}
    last_close = float(rows[-1]["close"])
    prior_high = pivots_high[-1][1]
    prior_low = pivots_low[-1][1]
    previous_high = pivots_high[-2][1]
    previous_low = pivots_low[-2][1]
    trend = "BULLISH" if prior_high > previous_high and prior_low > previous_low else (
        "BEARISH" if prior_high < previous_high and prior_low < previous_low else "RANGE"
    )
    bos = "BULLISH_BOS" if last_close > prior_high else (
        "BEARISH_BOS" if last_close < prior_low else None
    )
    choch = None
    if trend == "BEARISH" and last_close > prior_high:
        choch = "BULLISH_CHOCH"
    elif trend == "BULLISH" and last_close < prior_low:
        choch = "BEARISH_CHOCH"
    fvg = None
    # Three-candle imbalance: current low above candle-2 high, or current high below candle-2 low.
    if len(rows) >= 3:
        left, right = rows[-3], rows[-1]
        if float(right["low"]) > float(left["high"]):
            fvg = {"type": "BULLISH_FVG", "lower": float(left["high"]),
                   "upper": float(right["low"]), "formed_at": right["timestamp"]}
        elif float(right["high"]) < float(left["low"]):
            fvg = {"type": "BEARISH_FVG", "lower": float(right["high"]),
                   "upper": float(left["low"]), "formed_at": right["timestamp"]}
    return {
        "status": "OBSERVED", "structure": trend, "bos": bos, "choch": choch,
        "fvg": fvg, "last_close": last_close,
        "swing_high": prior_high, "swing_low": prior_low,
        "method": "2-sided confirmed OHLC swing pivots + 3-candle gap heuristic",
        "warning": "OHLC से वास्तविक order blocks या institutional liquidity सत्यापित नहीं होते।",
    }
