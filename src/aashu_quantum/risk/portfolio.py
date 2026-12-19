"""Portfolio-level safety checks for simulated orders only."""
from __future__ import annotations
import math
from collections.abc import Mapping
from typing import Any
from aashu_quantum.risk.gate import PaperOrderRequest, RiskLimits, evaluate_paper_order

def evaluate_portfolio_order(request: PaperOrderRequest, account: Mapping[str, Any], *, limits: RiskLimits = RiskLimits(), max_daily_loss_fraction: float = 0.03, max_drawdown_fraction: float = 0.10, max_gross_exposure_fraction: float = 1.0) -> dict[str, Any]:
    """Apply per-order and portfolio guardrails without changing account state."""
    def reject(reason: str) -> dict[str, Any]:
        return {"approved": False, "mode": "PAPER_ONLY", "reason": reason, "live_order_created": False}
    if not isinstance(account, Mapping): return reject("INVALID_ACCOUNT")
    required = ("equity", "day_start_equity", "peak_equity", "gross_exposure")
    values: dict[str, float] = {}
    for key in required:
        value = account.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value): return reject("INVALID_ACCOUNT_METRICS")
        values[key] = float(value)
    if any(values[k] <= 0 for k in ("equity", "day_start_equity", "peak_equity")) or values["gross_exposure"] < 0: return reject("INVALID_ACCOUNT_METRICS")
    for value in (max_daily_loss_fraction, max_drawdown_fraction, max_gross_exposure_fraction):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0 or value > 1: return reject("INVALID_PORTFOLIO_LIMIT")
    if account.get("kill_switch") is True: return reject("KILL_SWITCH_ACTIVE")
    if (values["day_start_equity"] - values["equity"]) / values["day_start_equity"] >= max_daily_loss_fraction: return reject("DAILY_LOSS_LIMIT_REACHED")
    if (values["peak_equity"] - values["equity"]) / values["peak_equity"] >= max_drawdown_fraction: return reject("MAX_DRAWDOWN_LIMIT_REACHED")
    base = evaluate_paper_order(request, limits)
    if not base["approved"]: return {**base, "live_order_created": False}
    projected = values["gross_exposure"] + float(base["notional"])
    if projected / values["equity"] > max_gross_exposure_fraction: return reject("MAX_GROSS_EXPOSURE_EXCEEDED")
    return {**base, "projected_gross_exposure": projected, "live_order_created": False, "portfolio_checks_passed": True}
