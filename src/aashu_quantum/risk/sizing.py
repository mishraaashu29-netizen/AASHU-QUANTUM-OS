"""Risk-budget position sizing for research and paper trading only."""
from __future__ import annotations

import math


def calculate_position_size(
    *,
    equity: float,
    entry_price: float,
    stop_price: float,
    side: str,
    risk_fraction: float = 0.01,
    max_notional: float = 10_000.0,
    quantity_step: float = 1.0,
) -> dict[str, object]:
    """Return a conservative quantity from a fixed equity risk budget.

    Quantity is rounded down to quantity_step. The result is a calculation only;
    it never submits or modifies an order. Prices and equity must be supplied by
    the caller and are not independently verified market data.
    """
    def reject(reason: str) -> dict[str, object]:
        return {"approved": False, "mode": "PAPER_ONLY", "reason": reason,
                "live_order_created": False}

    values = (equity, entry_price, stop_price, risk_fraction, max_notional, quantity_step)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
           for v in values):
        return reject("NON_FINITE_OR_NON_NUMERIC_INPUT")
    if equity <= 0 or entry_price <= 0 or stop_price <= 0 or max_notional <= 0 or quantity_step <= 0:
        return reject("VALUES_MUST_BE_POSITIVE")
    if not 0 < risk_fraction <= 0.02:
        return reject("RISK_FRACTION_OUT_OF_RANGE")
    if side not in {"BUY", "SELL"}:
        return reject("INVALID_SIDE")
    if side == "BUY" and stop_price >= entry_price:
        return reject("BUY_STOP_MUST_BE_BELOW_ENTRY")
    if side == "SELL" and stop_price <= entry_price:
        return reject("SELL_STOP_MUST_BE_ABOVE_ENTRY")

    risk_budget = equity * risk_fraction
    risk_per_unit = abs(entry_price - stop_price)
    risk_limited_quantity = risk_budget / risk_per_unit
    notional_limited_quantity = max_notional / entry_price
    raw_quantity = min(risk_limited_quantity, notional_limited_quantity)
    steps = math.floor(raw_quantity / quantity_step + 1e-12)
    quantity = steps * quantity_step
    if quantity <= 0:
        return reject("RISK_BUDGET_TOO_SMALL_FOR_QUANTITY_STEP")

    notional = quantity * entry_price
    estimated_risk = quantity * risk_per_unit
    return {
        "approved": True,
        "mode": "PAPER_ONLY",
        "side": side,
        "quantity": quantity,
        "entry_price": float(entry_price),
        "stop_price": float(stop_price),
        "risk_budget": risk_budget,
        "risk_per_unit": risk_per_unit,
        "estimated_risk": estimated_risk,
        "risk_fraction_used": estimated_risk / equity,
        "notional": notional,
        "risk_limited_quantity": risk_limited_quantity,
        "notional_limited_quantity": notional_limited_quantity,
        "quantity_step": quantity_step,
        "data_kind": "USER_SUPPLIED_UNVERIFIED_INPUTS",
        "live_verified": False,
        "live_order_created": False,
    }
