"""Dependency-free, causal technical indicators for ordered price series.

Outputs are aligned to the input index. Values are None until the required
lookback is available; no future observations are used.
"""
from __future__ import annotations

import math
from collections.abc import Iterable


def _prices(values: Iterable[float]) -> list[float]:
    result = list(values)
    if not result:
        raise ValueError("at least one price is required")
    for value in result:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("prices must be numeric")
        if not math.isfinite(value) or value <= 0:
            raise ValueError("prices must be finite and positive")
    return [float(value) for value in result]


def ema(values: Iterable[float], period: int) -> list[float | None]:
    """EMA seeded with the first complete SMA window."""
    data = _prices(values)
    if isinstance(period, bool) or period < 1:
        raise ValueError("period must be a positive integer")
    if len(data) < period:
        return [None] * len(data)
    out: list[float | None] = [None] * (period - 1)
    current = sum(data[:period]) / period
    out.append(current)
    alpha = 2.0 / (period + 1.0)
    for value in data[period:]:
        current = alpha * value + (1.0 - alpha) * current
        out.append(current)
    return out


def rsi(values: Iterable[float], period: int = 14) -> list[float | None]:
    """Wilder RSI; the first value appears after period price changes."""
    data = _prices(values)
    if isinstance(period, bool) or period < 1:
        raise ValueError("period must be a positive integer")
    out: list[float | None] = [None] * len(data)
    if len(data) <= period:
        return out
    changes = [data[i] - data[i - 1] for i in range(1, len(data))]
    gains = [max(change, 0.0) for change in changes]
    losses = [max(-change, 0.0) for change in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    def value(gain: float, loss: float) -> float:
        if loss == 0:
            return 100.0 if gain > 0 else 50.0
        return 100.0 - 100.0 / (1.0 + gain / loss)

    out[period] = value(avg_gain, avg_loss)
    for index in range(period + 1, len(data)):
        change_index = index - 1
        avg_gain = (avg_gain * (period - 1) + gains[change_index]) / period
        avg_loss = (avg_loss * (period - 1) + losses[change_index]) / period
        out[index] = value(avg_gain, avg_loss)
    return out


def atr(candles: Iterable[dict], period: int = 14) -> list[float | None]:
    """Wilder ATR from high/low/close candle dictionaries."""
    rows = list(candles)
    if isinstance(period, bool) or period < 1:
        raise ValueError("period must be a positive integer")
    if not rows:
        raise ValueError("at least one candle is required")
    true_ranges: list[float] = []
    previous_close: float | None = None
    for index, row in enumerate(rows):
        try:
            high, low, close = (float(row[k]) for k in ("high", "low", "close"))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"candle {index} requires numeric high, low and close") from exc
        if not all(math.isfinite(x) for x in (high, low, close)) or low <= 0 or high < low:
            raise ValueError(f"candle {index} has invalid OHLC values")
        tr = high - low if previous_close is None else max(
            high - low, abs(high - previous_close), abs(low - previous_close)
        )
        true_ranges.append(tr)
        previous_close = close
    out: list[float | None] = [None] * len(rows)
    if len(rows) < period:
        return out
    current = sum(true_ranges[:period]) / period
    out[period - 1] = current
    for index in range(period, len(rows)):
        current = (current * (period - 1) + true_ranges[index]) / period
        out[index] = current
    return out
