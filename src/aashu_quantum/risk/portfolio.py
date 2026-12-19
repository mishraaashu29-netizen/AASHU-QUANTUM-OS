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


def assess_portfolio_positions(
    *,
    equity: float,
    positions: list[Mapping[str, Any]],
    max_gross_exposure_fraction: float = 1.0,
    max_single_position_fraction: float = 0.25,
    max_total_stop_risk_fraction: float = 0.02,
) -> dict[str, Any]:
    """Assess long-position concentration and aggregate stop risk from supplied marks."""
    def valid_number(value: Any) -> bool:
        return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)

    if not valid_number(equity) or equity <= 0:
        raise ValueError("equity must be finite and positive")
    limits = {
        "max_gross_exposure_fraction": max_gross_exposure_fraction,
        "max_single_position_fraction": max_single_position_fraction,
        "max_total_stop_risk_fraction": max_total_stop_risk_fraction,
    }
    for name, value in limits.items():
        if not valid_number(value) or not 0 < value <= 1:
            raise ValueError(f"{name} must be greater than zero and at most one")
    if not isinstance(positions, list) or len(positions) > 500:
        raise ValueError("positions must be an array with at most 500 entries")

    seen: set[str] = set()
    details: list[dict[str, Any]] = []
    missing_stops: list[str] = []
    breaches: list[str] = []
    gross = total_risk = 0.0
    for position in positions:
        if not isinstance(position, Mapping):
            raise ValueError("each position must be an object")
        symbol = position.get("symbol")
        quantity, mark, stop = position.get("quantity"), position.get("mark_price"), position.get("stop_price")
        if not isinstance(symbol, str) or not symbol.strip() or len(symbol) > 40:
            raise ValueError("symbol must be a non-empty string up to 40 characters")
        symbol = symbol.strip().upper()
        if symbol in seen:
            raise ValueError(f"duplicate symbol: {symbol}")
        seen.add(symbol)
        if not valid_number(quantity) or quantity <= 0 or not valid_number(mark) or mark <= 0:
            raise ValueError(f"{symbol}: quantity and mark_price must be finite and positive")
        value = float(quantity) * float(mark)
        fraction = value / float(equity)
        gross += value
        if fraction > max_single_position_fraction + 1e-12:
            breaches.append(f"SINGLE_POSITION_LIMIT:{symbol}")
        stop_risk = None
        if stop is None:
            missing_stops.append(symbol)
        else:
            if not valid_number(stop) or stop <= 0 or stop >= mark:
                raise ValueError(f"{symbol}: long stop_price must be positive and below mark_price")
            stop_risk = (float(mark) - float(stop)) * float(quantity)
            total_risk += stop_risk
        details.append({"symbol": symbol, "quantity": float(quantity), "mark_price": float(mark),
                        "market_value": value, "equity_fraction": fraction,
                        "stop_price": float(stop) if stop is not None else None,
                        "estimated_stop_risk": stop_risk})
    gross_fraction = gross / float(equity)
    risk_fraction = total_risk / float(equity)
    if gross_fraction > max_gross_exposure_fraction + 1e-12:
        breaches.append("GROSS_EXPOSURE_LIMIT")
    if risk_fraction > max_total_stop_risk_fraction + 1e-12:
        breaches.append("TOTAL_STOP_RISK_LIMIT")
    status = "LIMIT_BREACH" if breaches else ("INCOMPLETE" if missing_stops else "WITHIN_LIMITS")
    return {
        "mode": "PAPER_ONLY", "status": status, "equity": float(equity),
        "gross_exposure": gross, "gross_exposure_fraction": gross_fraction,
        "total_estimated_stop_risk": total_risk if not missing_stops else None,
        "total_estimated_stop_risk_fraction": risk_fraction if not missing_stops else None,
        "missing_stop_symbols": missing_stops, "breaches": breaches, "limits": limits,
        "positions": details, "data_kind": "USER_SUPPLIED_UNVERIFIED_PORTFOLIO_AND_MARKS",
        "live_verified": False, "live_orders_enabled": False, "orders_created": False,
        "note": "Long-only estimate; fees, spread, slippage, gaps and stop execution uncertainty are excluded.",
    }
