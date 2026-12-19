"""Deterministic, explainable research council. Advisory only; never places orders."""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from aashu_quantum.features.indicators import atr, ema, rsi
from aashu_quantum.research.smc import analyze_smc


def _validate(candles: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    if len(candles) < 55:
        raise ValueError("at least 55 candles are required for the research council")
    rows: list[dict[str, Any]] = []
    previous: str | None = None
    for i, candle in enumerate(candles):
        if not isinstance(candle, Mapping):
            raise ValueError(f"candle {i} must be an object")
        stamp = candle.get("timestamp")
        if not isinstance(stamp, str) or not stamp or (previous is not None and stamp <= previous):
            raise ValueError("candle timestamps must be non-empty and strictly increasing")
        previous = stamp
        row: dict[str, Any] = {"timestamp": stamp}
        for key in ("open", "high", "low", "close"):
            value = candle.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"candle {i} {key} must be finite and positive")
            row[key] = float(value)
        if row["high"] < max(row["open"], row["low"], row["close"]) or row["low"] > min(row["open"], row["high"], row["close"]):
            raise ValueError(f"candle {i} has inconsistent OHLC values")
        rows.append(row)
    return rows


def analyze_market(candles: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Return five transparent agent assessments and a conservative consensus."""
    rows = _validate(candles)
    closes = [row["close"] for row in rows]
    ema20 = ema(closes, 20)[-1]
    ema50 = ema(closes, 50)[-1]
    rsi14 = rsi(closes, 14)[-1]
    atr14 = atr(rows, 14)[-1]
    smc_history = analyze_smc(rows, lookback=5)
    smc = smc_history[-1]
    chart_smc = [{**item, "index": index} for index, item in enumerate(smc_history[-120:])]

    trend_signal = "BUY" if ema20 > ema50 else "SELL" if ema20 < ema50 else "WAIT"
    if rsi14 is None or rsi14 >= 70 or rsi14 <= 30:
        quant_signal = "WAIT"
        quant_reason = "RSI is at an extreme or unavailable; momentum confirmation withheld."
    elif ema20 > ema50 and rsi14 > 50:
        quant_signal = "BUY"
        quant_reason = "EMA20 above EMA50 and RSI above 50."
    elif ema20 < ema50 and rsi14 < 50:
        quant_signal = "SELL"
        quant_reason = "EMA20 below EMA50 and RSI below 50."
    else:
        quant_signal = "WAIT"
        quant_reason = "Trend and momentum are not aligned."

    smc_signal = "BUY" if smc["bos_bullish"] else "SELL" if smc["bos_bearish"] else "WAIT"
    normalized_atr = atr14 / closes[-1] if atr14 is not None else None
    volatility_signal = "HIGH" if normalized_atr is not None and normalized_atr >= 0.03 else "NORMAL"
    volatility_vote = "WAIT" if volatility_signal == "HIGH" else "NEUTRAL"

    directional = [trend_signal, quant_signal, smc_signal]
    buy_votes = directional.count("BUY")
    sell_votes = directional.count("SELL")
    if volatility_vote == "WAIT":
        decision = "WAIT"
        consensus_reason = "Volatility agent applies a conservative wait condition."
    elif buy_votes >= 2 and sell_votes == 0:
        decision = "BUY"
        consensus_reason = "At least two directional agents agree on BUY."
    elif sell_votes >= 2 and buy_votes == 0:
        decision = "SELL"
        consensus_reason = "At least two directional agents agree on SELL."
    else:
        decision = "WAIT"
        consensus_reason = "No unambiguous two-agent directional agreement."

    risk_critic = {
        "agent": "Risk Critic",
        "signal": "REVIEW_REQUIRED",
        "checks": {
            "minimum_history": True,
            "ohlc_validation": True,
            "volatility_not_high": volatility_signal != "HIGH",
            "live_execution_disabled": True,
        },
        "reason": "Research output only. Position sizing, portfolio exposure and owner-approved risk limits must be checked separately.",
    }
    agents = [
        {"agent": "Trend Agent", "signal": trend_signal,
         "metrics": {"ema20": ema20, "ema50": ema50},
         "reason": "EMA20 versus EMA50."},
        {"agent": "SMC Agent", "signal": smc_signal,
         "metrics": {k: smc[k] for k in ("bos_bullish", "bos_bearish", "choch_bullish", "choch_bearish", "fvg_bullish", "fvg_bearish")},
         "reason": "Latest causal market-structure flags."},
        {"agent": "Quant Agent", "signal": quant_signal,
         "metrics": {"rsi14": rsi14}, "reason": quant_reason},
        {"agent": "Volatility Agent", "signal": volatility_signal,
         "metrics": {"atr14": atr14, "atr_pct": normalized_atr},
         "reason": "ATR as a fraction of latest close; 3% threshold is a conservative default."},
        risk_critic,
    ]
    return {
        "mode": "RESEARCH_ONLY",
        "decision": decision,
        "consensus": {"buy_votes": buy_votes, "sell_votes": sell_votes, "directional_agents": 3,
                      "reason": consensus_reason},
        "agents": agents,
        "smc_history": chart_smc,
        "latest_price": closes[-1],
        "live_orders_enabled": False,
        "paper_order_created": False,
        "disclaimer": "Deterministic research signals are not financial advice or validated trading performance.",
    }
