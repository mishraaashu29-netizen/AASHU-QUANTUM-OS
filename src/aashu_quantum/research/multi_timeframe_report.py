"""Conservative multi-timeframe confluence for verified Angel One candle sets."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from aashu_quantum.research.angelone_report import analyze_verified_candles
from aashu_quantum.research.smc_structure import analyze_smc_structure

REQUIRED_TIMEFRAMES = ("5m", "15m", "1h")


def analyze_verified_multi_timeframe(
    frames: Mapping[str, Sequence[Mapping[str, Any]]],
) -> dict[str, Any]:
    missing = [name for name in REQUIRED_TIMEFRAMES
               if name not in frames or not frames[name]]
    if missing:
        counts = {name: len(frames[name]) if name in frames else 0
                  for name in REQUIRED_TIMEFRAMES}
        return {
            "status": "INCOMPLETE_TIMEFRAMES", "decision": "WAIT",
            "headline": "अभी ट्रेड नहीं — सभी timeframe का valid candle data उपलब्ध नहीं है।",
            "missing_timeframes": missing, "candle_counts": counts,
            "timeframes": {}, "live_orders_enabled": False,
            "paper_order_created": False,
        }
    reports = {name: analyze_verified_candles(frames[name], timeframe=name)
               for name in REQUIRED_TIMEFRAMES}
    smc = analyze_smc_structure(frames["15m"])
    decisions = [reports[name]["decision"] for name in REQUIRED_TIMEFRAMES]
    aligned_buy = all(value == "BUY" for value in decisions)
    aligned_sell = all(value == "SELL" for value in decisions)
    smc_buy = smc.get("structure") == "BULLISH" and smc.get("choch") != "BEARISH_CHOCH"
    smc_sell = smc.get("structure") == "BEARISH" and smc.get("choch") != "BULLISH_CHOCH"
    if aligned_buy and smc_buy:
        decision, alignment = "BUY", "BULLISH_CONFLUENCE"
        headline = "तीनों timeframe bullish हैं और swing structure भी साथ दे रहा है। पहले paper mode में जाँचें।"
    elif aligned_sell and smc_sell:
        decision, alignment = "SELL", "BEARISH_CONFLUENCE"
        headline = "तीनों timeframe bearish हैं और swing structure भी साथ दे रहा है। पहले paper mode में जाँचें।"
    else:
        decision, alignment = "WAIT", "NO_FULL_CONFLUENCE"
        headline = "अभी ट्रेड नहीं — timeframe और SMC structure का पूरा मेल नहीं है।"
    return {
        "status": "ANALYZED", "decision": decision, "alignment": alignment,
        "headline": headline, "timeframes": reports, "smc_15m": smc,
        "reasons": [
            "5m, 15m और 1h तीनों का directional agreement आवश्यक है।",
            "15m swing structure confirmation भी आवश्यक है।",
            "किसी एक timeframe में WAIT या disagreement हो तो final decision WAIT रहता है।",
        ],
        "confidence": None, "entry": None, "stop_loss": None, "targets": [],
        "data_kind": "AUTHENTICATED_HISTORICAL_OHLCV",
        "live_verified": False, "live_orders_enabled": False,
        "paper_order_created": False,
        "disclaimer": "यह deterministic heuristic है; profitability या signal accuracy प्रमाणित नहीं है।",
    }
