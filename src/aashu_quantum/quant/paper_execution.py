"""In-memory paper execution; never connects to a broker or places live orders."""
from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from aashu_quantum.risk.gate import PaperOrderRequest, RiskLimits
from aashu_quantum.risk.portfolio import evaluate_portfolio_order


def _reject(reason: str) -> dict[str, Any]:
    return {"executed": False, "mode": "PAPER_ONLY", "reason": reason,
            "live_order_created": False}


def execute_paper_order(
    request: PaperOrderRequest,
    account: Mapping[str, Any],
    *,
    limits: RiskLimits = RiskLimits(),
    fee_rate: float = 0.0005,
    max_daily_loss_fraction: float = 0.03,
    max_drawdown_fraction: float = 0.10,
    max_gross_exposure_fraction: float = 1.0,
) -> dict[str, Any]:
    """Return a new simulated account only after validation and all risk checks.

    This first ledger model uses reference-price fills and a conservative
    additive gross-exposure estimate. It does not model margin, financing,
    partial fills, mark-to-market, or exchange execution.
    """
    if (isinstance(fee_rate, bool) or not isinstance(fee_rate, (int, float))
            or not math.isfinite(fee_rate) or not 0 <= fee_rate < 1):
        return _reject("INVALID_FEE_RATE")
    if not isinstance(account, Mapping):
        return _reject("INVALID_ACCOUNT_BALANCE")

    raw_cash = account.get("cash")
    raw_fees = account.get("fees_paid", 0.0)
    raw_positions = account.get("positions", {})
    if (isinstance(raw_cash, bool) or not isinstance(raw_cash, (int, float))
            or not math.isfinite(raw_cash) or raw_cash < 0):
        return _reject("INVALID_ACCOUNT_BALANCE")
    if (isinstance(raw_fees, bool) or not isinstance(raw_fees, (int, float))
            or not math.isfinite(raw_fees) or raw_fees < 0):
        return _reject("INVALID_ACCOUNT_BALANCE")
    if not isinstance(raw_positions, Mapping):
        return _reject("INVALID_ACCOUNT_POSITIONS")
    positions: dict[str, float] = {}
    for symbol, quantity in raw_positions.items():
        if (not isinstance(symbol, str) or not symbol.strip()
                or isinstance(quantity, bool) or not isinstance(quantity, (int, float))
                or not math.isfinite(quantity)):
            return _reject("INVALID_ACCOUNT_POSITIONS")
        positions[symbol] = float(quantity)

    check = evaluate_portfolio_order(
        request, account, limits=limits,
        max_daily_loss_fraction=max_daily_loss_fraction,
        max_drawdown_fraction=max_drawdown_fraction,
        max_gross_exposure_fraction=max_gross_exposure_fraction,
    )
    if not check["approved"]:
        return {"executed": False, **check, "live_order_created": False}

    signed_quantity = float(request.quantity) * (1 if request.side == "BUY" else -1)
    notional = abs(signed_quantity * float(request.reference_price))
    fee = notional * float(fee_rate)
    cash_delta = signed_quantity * float(request.reference_price) + fee
    cash = float(raw_cash)
    if request.side == "BUY" and cash_delta > cash:
        return _reject("INSUFFICIENT_CASH")

    next_positions = dict(positions)
    next_positions[request.symbol] = next_positions.get(request.symbol, 0.0) + signed_quantity
    if abs(next_positions[request.symbol]) < 1e-12:
        del next_positions[request.symbol]

    updated = dict(account)
    updated["cash"] = cash - cash_delta
    updated["positions"] = next_positions
    updated["gross_exposure"] = float(check["projected_gross_exposure"])
    updated["fees_paid"] = float(raw_fees) + fee
    trade = {
        "symbol": request.symbol, "side": request.side,
        "quantity": request.quantity, "fill_price": request.reference_price,
        "fee": fee, "mode": "PAPER_ONLY",
    }
    return {
        "executed": True, "mode": "PAPER_ONLY", "trade": trade,
        "account": updated, "live_order_created": False,
    }
