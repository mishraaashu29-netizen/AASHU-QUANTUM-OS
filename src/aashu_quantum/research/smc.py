"""Causal market-structure candidates (research only, not trade instructions).

Break levels are calculated from preceding candles only. FVG flags use the
current candle and the candle two bars earlier. No pivot is backdated.
"""
from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from typing import Any


def analyze_smc(candles: Iterable[Mapping[str, Any]], lookback: int = 5) -> list[dict[str, Any]]:
    if isinstance(lookback, bool) or not isinstance(lookback, int) or lookback < 2:
        raise ValueError("lookback must be an integer >= 2")
    rows = list(candles)
    if not rows:
        raise ValueError("at least one candle is required")

    normalized: list[dict[str, float]] = []
    for index, row in enumerate(rows):
        try:
            o, h, low, c = (float(row[k]) for k in ("open", "high", "low", "close"))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"candle {index} requires numeric OHLC values") from exc
        if not all(math.isfinite(x) and x > 0 for x in (o, h, low, c)):
            raise ValueError(f"candle {index} has invalid OHLC values")
        if h < max(o, low, c) or low > min(o, h, c):
            raise ValueError(f"candle {index} has inconsistent OHLC values")
        normalized.append({"open": o, "high": h, "low": low, "close": c})

    trend = "NEUTRAL"
    result: list[dict[str, Any]] = []
    for i, candle in enumerate(normalized):
        prior = normalized[max(0, i - lookback):i]
        prior_high = max((x["high"] for x in prior), default=None)
        prior_low = min((x["low"] for x in prior), default=None)
        bull_bos = prior_high is not None and len(prior) == lookback and candle["close"] > prior_high
        bear_bos = prior_low is not None and len(prior) == lookback and candle["close"] < prior_low
        bull_choch = bool(bull_bos and trend == "BEARISH")
        bear_choch = bool(bear_bos and trend == "BULLISH")
        if bull_bos:
            trend = "BULLISH"
        elif bear_bos:
            trend = "BEARISH"

        bull_fvg = i >= 2 and candle["low"] > normalized[i - 2]["high"]
        bear_fvg = i >= 2 and candle["high"] < normalized[i - 2]["low"]
        result.append({
            "index": i,
            "prior_swing_high": prior_high,
            "prior_swing_low": prior_low,
            "bos_bullish": bool(bull_bos),
            "bos_bearish": bool(bear_bos),
            "choch_bullish": bull_choch,
            "choch_bearish": bear_choch,
            "fvg_bullish": bool(bull_fvg),
            "fvg_bearish": bool(bear_fvg),
            "trend_state": trend,
            "smc_signal": "BULLISH" if bull_bos else "BEARISH" if bear_bos else "NEUTRAL",
        })
    return result
