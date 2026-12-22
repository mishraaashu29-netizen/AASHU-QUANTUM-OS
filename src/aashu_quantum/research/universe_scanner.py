"""Deterministic, fail-closed universe scanner for supplied OHLCV candles.

This module ranks research candidates only. It does not predict prices or place orders.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Iterable, Mapping, Sequence


@dataclass(frozen=True)
class ScanResult:
    symbol: str
    status: str
    score: int
    last_close: float | None
    ema20: float | None
    ema50: float | None
    rsi14: float | None
    atr14: float | None
    volume_ratio: float | None
    reasons: tuple[str, ...]
    bars: int

    def to_dict(self) -> dict:
        result = asdict(self)
        result["reasons"] = list(self.reasons)
        return result


def _number(row: Mapping, key: str) -> float:
    value = float(row[key])
    if not isfinite(value):
        raise ValueError(f"{key} must be finite")
    return value


def _ema(values: Sequence[float], period: int) -> float:
    alpha = 2.0 / (period + 1.0)
    current = sum(values[:period]) / period
    for value in values[period:]:
        current = alpha * value + (1.0 - alpha) * current
    return current


def _rsi(values: Sequence[float], period: int = 14) -> float:
    changes = [values[i] - values[i - 1] for i in range(1, len(values))]
    gains = [max(change, 0.0) for change in changes]
    losses = [max(-change, 0.0) for change in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for gain, loss in zip(gains[period:], losses[period:]):
        avg_gain = ((period - 1) * avg_gain + gain) / period
        avg_loss = ((period - 1) * avg_loss + loss) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    return 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)


def _validated_rows(candles: Iterable[Mapping]) -> list[dict[str, float]]:
    rows = []
    for index, candle in enumerate(candles):
        try:
            row = {key: _number(candle, key) for key in ("open", "high", "low", "close", "volume")}
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid candle at index {index}: {exc}") from exc
        if row["volume"] < 0 or row["low"] <= 0:
            raise ValueError(f"invalid price or volume at index {index}")
        if row["high"] < max(row["open"], row["close"], row["low"]):
            raise ValueError(f"invalid high at index {index}")
        if row["low"] > min(row["open"], row["close"], row["high"]):
            raise ValueError(f"invalid low at index {index}")
        rows.append(row)
    return rows


def scan_symbol(symbol: str, candles: Iterable[Mapping]) -> ScanResult:
    """Score one symbol from chronological, closed OHLCV bars; insufficient data waits."""
    clean_symbol = str(symbol).strip().upper()
    if not clean_symbol:
        raise ValueError("symbol is required")
    rows = _validated_rows(candles)
    if len(rows) < 55:
        return ScanResult(clean_symbol, "WAIT", 0, rows[-1]["close"] if rows else None,
                          None, None, None, None, None,
                          ("Insufficient history: at least 55 closed candles required.",), len(rows))

    closes = [row["close"] for row in rows]
    ema20 = _ema(closes, 20)
    ema50 = _ema(closes, 50)
    rsi14 = _rsi(closes)
    true_ranges = []
    for index, row in enumerate(rows):
        previous_close = closes[index - 1] if index else row["close"]
        true_ranges.append(max(row["high"] - row["low"],
                               abs(row["high"] - previous_close),
                               abs(row["low"] - previous_close)))
    atr14 = sum(true_ranges[-14:]) / 14.0
    prior_volumes = [row["volume"] for row in rows[-21:-1]]
    baseline_volume = sum(prior_volumes) / len(prior_volumes)
    volume_ratio = rows[-1]["volume"] / baseline_volume if baseline_volume > 0 else 0.0

    score = 0
    reasons = []
    if ema20 > ema50:
        score += 2
        reasons.append("EMA20 above EMA50")
    elif ema20 < ema50:
        score -= 2
        reasons.append("EMA20 below EMA50")
    else:
        reasons.append("EMA trend neutral")

    if closes[-1] > ema20:
        score += 1
        reasons.append("Close above EMA20")
    elif closes[-1] < ema20:
        score -= 1
        reasons.append("Close below EMA20")

    if 50 <= rsi14 <= 68:
        score += 1
        reasons.append("RSI momentum supportive")
    elif rsi14 < 35:
        reasons.append("RSI weak; no long confirmation")
    elif rsi14 > 75:
        reasons.append("RSI stretched; avoid chasing")

    if volume_ratio >= 1.5:
        score += 1 if closes[-1] >= rows[-1]["open"] else -1
        reasons.append("Volume expansion confirmed")
    else:
        reasons.append("No strong volume expansion")

    if score >= 4:
        status = "BULLISH_CANDIDATE"
    elif score <= -3:
        status = "BEARISH_CANDIDATE"
    else:
        status = "WAIT"

    return ScanResult(clean_symbol, status, score, closes[-1], ema20, ema50,
                      rsi14, atr14, volume_ratio, tuple(reasons), len(rows))


def scan_universe(universe: Mapping[str, Iterable[Mapping]]) -> dict:
    """Scan many symbols independently and return ranked candidates plus data errors."""
    results = []
    rejected = []
    for symbol, candles in universe.items():
        try:
            results.append(scan_symbol(symbol, candles).to_dict())
        except (TypeError, ValueError) as exc:
            rejected.append({"symbol": str(symbol).strip().upper(), "error": str(exc)})
    results.sort(key=lambda item: (-abs(item["score"]), item["symbol"]))
    return {
        "engine": "AASHU_DETERMINISTIC_UNIVERSE_SCANNER_V1",
        "mode": "RESEARCH_ONLY",
        "results": results,
        "rejected": rejected,
        "summary": {
            "scanned": len(results) + len(rejected),
            "valid": len(results),
            "rejected": len(rejected),
            "bullish_candidates": sum(item["status"] == "BULLISH_CANDIDATE" for item in results),
            "bearish_candidates": sum(item["status"] == "BEARISH_CANDIDATE" for item in results),
            "wait": sum(item["status"] == "WAIT" for item in results),
        },
        "disclaimer": "Candidate ranking only; not a trade instruction. No orders are created.",
    }
