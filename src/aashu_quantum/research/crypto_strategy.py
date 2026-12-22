"""Independent, fail-closed BTC/ETH crypto strategy research.

Signals are research outputs only. This module never places orders.
"""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from aashu_quantum.research.crypto_profiles import get_crypto_profile


def _ema(values: list[float], period: int) -> float:
    if len(values) < period:
        raise ValueError("insufficient candles for EMA")
    alpha = 2.0 / (period + 1)
    result = sum(values[:period]) / period
    for value in values[period:]:
        result = alpha * value + (1.0 - alpha) * result
    return result


def _rsi(values: list[float], period: int) -> float:
    if len(values) <= period:
        raise ValueError("insufficient candles for RSI")
    changes = [right - left for left, right in zip(values, values[1:])]
    gains = [max(change, 0.0) for change in changes]
    losses = [max(-change, 0.0) for change in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for gain, loss in zip(gains[period:], losses[period:]):
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
    if avg_loss == 0:
        return 100.0 if avg_gain else 50.0
    return 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)


def analyze_crypto_symbol(
    symbol: str, candles: Sequence[Mapping[str, Any]], *, timeframe: str
) -> dict[str, Any]:
    """Analyze one symbol independently; missing/invalid data always returns WAIT."""
    profile = get_crypto_profile(symbol)
    if not isinstance(timeframe, str) or timeframe not in {
        "1m", "2m", "3m", "4m", "5m", "15m", "30m", "1h", "2h", "3h", "4h"
    }:
        raise ValueError("unsupported crypto timeframe")
    if not isinstance(candles, Sequence) or isinstance(candles, (str, bytes)):
        raise ValueError("candles must be a sequence")
    minimum = max(profile.trend_slow_ema + 2, profile.volume_baseline_period + 1,
                  profile.momentum_rsi_period + 2, profile.volatility_atr_period + 2)
    if len(candles) < minimum:
        return {
            "symbol": profile.symbol, "market_family": profile.market_family,
            "timeframe": timeframe, "decision": "WAIT",
            "reason": f"Insufficient candles: need at least {minimum}, received {len(candles)}.",
            "data_quality": "INSUFFICIENT_HISTORY", "candle_count": len(candles),
            "live_verified": False, "paper_order_created": False,
        }

    clean: list[dict[str, float]] = []
    for row in candles:
        if not isinstance(row, Mapping):
            raise ValueError("each candle must be an object")
        try:
            item = {key: float(row[key]) for key in ("open", "high", "low", "close", "volume")}
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("candles require numeric OHLCV fields") from exc
        if any(not math.isfinite(value) for value in item.values()):
            raise ValueError("candle values must be finite")
        if min(item["open"], item["high"], item["low"], item["close"]) <= 0 or item["volume"] < 0:
            raise ValueError("candle prices must be positive and volume non-negative")
        if item["high"] < max(item["open"], item["close"], item["low"]) or item["low"] > min(item["open"], item["close"], item["high"]):
            raise ValueError("invalid OHLC candle")
        clean.append(item)

    closes = [row["close"] for row in clean]
    fast = _ema(closes, profile.trend_fast_ema)
    slow = _ema(closes, profile.trend_slow_ema)
    rsi = _rsi(closes, profile.momentum_rsi_period)
    true_ranges = []
    for previous, current in zip(clean, clean[1:]):
        true_ranges.append(max(
            current["high"] - current["low"],
            abs(current["high"] - previous["close"]),
            abs(current["low"] - previous["close"]),
        ))
    atr = sum(true_ranges[-profile.volatility_atr_period:]) / profile.volatility_atr_period
    volumes = [row["volume"] for row in clean]
    baseline = sum(volumes[-profile.volume_baseline_period - 1:-1]) / profile.volume_baseline_period
    volume_ratio = volumes[-1] / baseline if baseline > 0 else None
    last = closes[-1]

    trend_up, trend_down = fast > slow, fast < slow
    volume_confirmed = volume_ratio is not None and volume_ratio >= 1.0
    if trend_up and 52.0 <= rsi <= 70.0 and volume_confirmed:
        decision = "BUY"
        stop = last - profile.stop_atr_multiple * atr
        reason = "Uptrend, positive momentum, and volume confirmation."
    elif trend_down and 30.0 <= rsi <= 48.0 and volume_confirmed:
        decision = "SELL"
        stop = last + profile.stop_atr_multiple * atr
        reason = "Downtrend, negative momentum, and volume confirmation."
    else:
        decision, stop = "WAIT", None
        reason = "Entry conditions are not fully aligned; no trade setup."

    return {
        "symbol": profile.symbol, "market_family": profile.market_family,
        "timeframe": timeframe, "decision": decision, "reason": reason,
        "latest_price": last, "ema_fast": fast, "ema_slow": slow,
        "rsi": rsi, "atr": atr, "volume_ratio": volume_ratio,
        "stop_reference": stop, "candle_count": len(clean),
        "data_quality": "STRUCTURALLY_VALIDATED_INPUT",
        "live_verified": False, "paper_order_created": False,
    }
