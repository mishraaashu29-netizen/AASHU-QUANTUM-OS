"""Explainable, conservative research report for authenticated Angel One candles.

This is a heuristic research aid, not a validated profitable strategy or order system.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from aashu_quantum.data.quality import validate_candles


def _ema(values: Sequence[float], period: int) -> float:
    alpha = 2.0 / (period + 1.0)
    value = values[0]
    for item in values[1:]:
        value = alpha * item + (1.0 - alpha) * value
    return value


def analyze_verified_candles(candles: Sequence[Mapping[str, Any]], *, timeframe: str) -> dict[str, Any]:
    """Create an evidence-led report; abstain if the candle sample is insufficient."""
    validated = validate_candles(candles)
    rows = validated["candles"]
    if len(rows) < 50:
        return {
            "status": "INSUFFICIENT_DATA", "decision": "WAIT",
            "headline": "अभी ट्रेड नहीं — कम से कम 50 candles चाहिए।",
            "candle_count": len(rows), "timeframe": timeframe,
            "live_orders_enabled": False,
        }
    closes = [float(row["close"]) for row in rows]
    ema20 = _ema(closes[-min(len(closes), 100):], 20)
    ema50 = _ema(closes[-min(len(closes), 200):], 50)
    latest = rows[-1]
    price = closes[-1]
    volumes = [float(row.get("volume", 0.0)) for row in rows]
    has_volume = all("volume" in row for row in rows) and sum(volumes) > 0
    vwap = None
    if has_volume:
        typical = [(float(r["high"]) + float(r["low"]) + float(r["close"])) / 3.0 for r in rows]
        total_volume = sum(volumes)
        vwap = sum(p * v for p, v in zip(typical, volumes)) / total_volume
    recent = rows[-20:]
    support = min(float(row["low"]) for row in recent)
    resistance = max(float(row["high"]) for row in recent)
    bullish = price > ema20 > ema50 and (vwap is None or price > vwap)
    bearish = price < ema20 < ema50 and (vwap is None or price < vwap)
    if bullish:
        decision, bias = "BUY", "BULLISH"
        reasons = ["Price EMA 20 और EMA 50 के ऊपर है", "EMA 20, EMA 50 के ऊपर है"]
        if vwap is not None:
            reasons.append("Price VWAP के ऊपर है")
    elif bearish:
        decision, bias = "SELL", "BEARISH"
        reasons = ["Price EMA 20 और EMA 50 के नीचे है", "EMA 20, EMA 50 के नीचे है"]
        if vwap is not None:
            reasons.append("Price VWAP के नीचे है")
    else:
        decision, bias = "WAIT", "MIXED"
        reasons = ["EMA/VWAP में पूरा directional agreement नहीं है"]
    if not has_volume:
        decision, bias = "WAIT", "VOLUME_UNAVAILABLE"
        reasons.append("Volume उपलब्ध नहीं; confirmation अधूरा है")
    return {
        "status": "ANALYZED", "decision": decision, "bias": bias,
        "headline": {
            "BUY": "Bullish setup दिख रहा है — पहले paper mode में जाँचें।",
            "SELL": "Bearish setup दिख रहा है — पहले paper mode में जाँचें।",
            "WAIT": "अभी ट्रेड नहीं — confirmation अधूरा है।",
        }[decision],
        "timeframe": timeframe, "candle_count": len(rows),
        "last_candle_timestamp": latest["timestamp"],
        "price": price, "ema20": round(ema20, 4), "ema50": round(ema50, 4),
        "vwap": round(vwap, 4) if vwap is not None else None,
        "support_20_candles": round(support, 4),
        "resistance_20_candles": round(resistance, 4),
        "reasons": reasons,
        "method": "EMA20/EMA50 + VWAP + 20-candle range; deterministic heuristic",
        "confidence": None, "entry": None, "stop_loss": None, "targets": [],
        "disclaimer": "यह heuristic research है, tested profitability या guaranteed signal नहीं।",
        "live_orders_enabled": False, "paper_order_created": False,
    }
