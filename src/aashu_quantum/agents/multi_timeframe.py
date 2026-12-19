"""Deterministic multi-timeframe alignment for unverified user-supplied candles."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from aashu_quantum.agents.council import analyze_market

SUPPORTED_TIMEFRAMES = ("1m", "5m", "15m", "1h", "4h", "1d")


def analyze_multi_timeframe(
    frames: Mapping[str, Sequence[Mapping[str, Any]]],
) -> dict[str, Any]:
    """Compare independent timeframe candle sets without inventing missing data."""
    if not isinstance(frames, Mapping):
        raise ValueError("frames must be an object mapping timeframe names to candle arrays")
    if not 2 <= len(frames) <= len(SUPPORTED_TIMEFRAMES):
        raise ValueError("provide between two and six supported timeframes")
    unknown = [name for name in frames if name not in SUPPORTED_TIMEFRAMES]
    if unknown:
        raise ValueError(f"unsupported timeframe: {unknown[0]}")

    ordered = [name for name in SUPPORTED_TIMEFRAMES if name in frames]
    reports: dict[str, Any] = {}
    decisions: list[str] = []
    for timeframe in ordered:
        candles = frames[timeframe]
        if not isinstance(candles, Sequence) or isinstance(candles, (str, bytes)):
            raise ValueError(f"{timeframe} candles must be an array")
        report = analyze_market(candles)
        decision = report["decision"]
        decisions.append(decision)
        reports[timeframe] = {
            "decision": decision,
            "latest_price": report["latest_price"],
            "consensus": report["consensus"],
            "agents": report["agents"],
            "candle_count": len(candles),
            "latest_timestamp": candles[-1]["timestamp"],
        }

    directional = {decision for decision in decisions if decision in {"BUY", "SELL"}}
    if len(directional) > 1:
        alignment, decision = "CONFLICTED", "WAIT"
        reason = "Timeframes disagree; directional consensus is withheld."
    elif len(directional) == 1 and all(item in directional for item in decisions):
        alignment, decision = "ALIGNED", next(iter(directional))
        reason = "Every supplied timeframe independently agrees."
    elif len(directional) == 1:
        alignment, decision = "PARTIAL", "WAIT"
        reason = "At least one timeframe is WAIT; full alignment is not confirmed."
    else:
        alignment, decision = "NO_DIRECTION", "WAIT"
        reason = "No supplied timeframe produced a directional decision."

    return {
        "mode": "RESEARCH_ONLY",
        "alignment": alignment,
        "decision": decision,
        "timeframes": reports,
        "reason": reason,
        "data_kind": "USER_SUPPLIED_UNVERIFIED_CANDLES",
        "live_verified": False,
        "live_orders_enabled": False,
        "paper_order_created": False,
    }
