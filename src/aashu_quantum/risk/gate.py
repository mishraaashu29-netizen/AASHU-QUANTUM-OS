"""Deterministic pre-trade gate for paper-only orders."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class RiskLimits:
    max_risk_fraction: float = 0.01
    max_order_notional: float = 10_000.0
    kill_switch: bool = False


@dataclass(frozen=True)
class PaperOrderRequest:
    symbol: str
    side: str
    quantity: float
    reference_price: float
    stop_price: float


def evaluate_paper_order(
    request: PaperOrderRequest, limits: RiskLimits = RiskLimits()
) -> dict[str, object]:
    """Approve/reject a simulated order; this function never places an order."""
    def reject(reason: str) -> dict[str, object]:
        return {"approved": False, "mode": "PAPER_ONLY", "reason": reason}

    if limits.kill_switch:
        return reject("KILL_SWITCH_ACTIVE")
    if not isinstance(request.symbol, str) or not request.symbol or request.symbol.strip() != request.symbol:
        return reject("INVALID_SYMBOL")
    if not isinstance(request.side, str) or request.side not in {"BUY", "SELL"}:
        return reject("INVALID_SIDE")
    numbers = (request.quantity, request.reference_price, request.stop_price,
               limits.max_risk_fraction, limits.max_order_notional)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
           for v in numbers):
        return reject("NON_FINITE_OR_NON_NUMERIC_INPUT")
    if request.quantity <= 0 or request.reference_price <= 0 or request.stop_price <= 0:
        return reject("PRICE_AND_QUANTITY_MUST_BE_POSITIVE")
    if limits.max_risk_fraction <= 0 or limits.max_risk_fraction > 0.02:
        return reject("RISK_LIMIT_OUT_OF_RANGE")
    if limits.max_order_notional <= 0:
        return reject("INVALID_NOTIONAL_LIMIT")
    if request.side == "BUY" and request.stop_price >= request.reference_price:
        return reject("BUY_STOP_MUST_BE_BELOW_REFERENCE")
    if request.side == "SELL" and request.stop_price <= request.reference_price:
        return reject("SELL_STOP_MUST_BE_ABOVE_REFERENCE")

    notional = request.quantity * request.reference_price
    risk_amount = request.quantity * abs(request.reference_price - request.stop_price)
    if notional > limits.max_order_notional:
        return reject("MAX_ORDER_NOTIONAL_EXCEEDED")
    if risk_amount / notional > limits.max_risk_fraction:
        return reject("PER_TRADE_RISK_LIMIT_EXCEEDED")

    return {
        "approved": True,
        "mode": "PAPER_ONLY",
        "symbol": request.symbol,
        "side": request.side,
        "quantity": request.quantity,
        "reference_price": request.reference_price,
        "stop_price": request.stop_price,
        "notional": notional,
        "risk_amount": risk_amount,
        "live_order_created": False,
    }
