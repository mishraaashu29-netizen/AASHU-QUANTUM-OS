"""In-memory paper execution; never connects to a broker or places live orders."""
from __future__ import annotations
import math
from collections.abc import Mapping
from typing import Any
from aashu_quantum.risk.gate import PaperOrderRequest, RiskLimits
from aashu_quantum.risk.portfolio import evaluate_portfolio_order

def execute_paper_order(request: PaperOrderRequest, account: Mapping[str, Any], *, limits: RiskLimits = RiskLimits(), fee_rate: float = 0.0005, max_daily_loss_fraction: float = 0.03, max_drawdown_fraction: float = 0.10, max_gross_exposure_fraction: float = 1.0) -> dict[str, Any]:
    """Return an updated simulated account only when every risk check passes."""
    if isinstance(fee_rate, bool) or not isinstance(fee_rate, (int, float)) or not math.isfinite(fee_rate) or not 0 <= fee_rate < 1:
        return {"executed": False, "mode": "PAPER_ONLY", "reason": "INVALID_FEE_RATE", "live_order_created": False}
    check = evaluate_portfolio_order(request, account, limits=limits, max_daily_loss_fraction=max_daily_loss_fraction, max_drawdown_fraction=max_drawdown_fraction, max_gross_exposure_fraction=max_gross_exposure_fraction)
    if not check["approved"]: return {"executed": False, **check, "live_order_created": False}
    try:
        cash = float(account["cash"])
        positions = dict(account.get("positions", {}))
    except (KeyError, TypeError, ValueError):
        return {"executed": False, "mode": "PAPER_ONLY", "reason": "INVALID_ACCOUNT_BALANCE", "live_order_created": False}
    if not math.isfinite(cash) or not isinstance(positions, dict): return {"executed": False, "mode": "PAPER_ONLY", "reason": "INVALID_ACCOUNT_BALANCE", "live_order_created": False}
    signed_quantity = float(request.quantity) * (1 if request.side == "BUY" else -1)
    fee = abs(signed_quantity * request.reference_price) * fee_rate
    next_positions = dict(positions)
    next_positions[request.symbol] = float(next_positions.get(request.symbol, 0.0)) + signed_quantity
    if abs(next_positions[request.symbol]) < 1e-12: del next_positions[request.symbol]
    updated = dict(account)
    updated["cash"] = cash - signed_quantity * request.reference_price - fee
    updated["positions"] = next_positions
    updated["gross_exposure"] = float(check["projected_gross_exposure"])
    updated["fees_paid"] = float(account.get("fees_paid", 0.0)) + fee
    trade = {"symbol": request.symbol, "side": request.side, "quantity": request.quantity, "fill_price": request.reference_price, "fee": fee, "mode": "PAPER_ONLY"}
    return {"executed": True, "mode": "PAPER_ONLY", "trade": trade, "account": updated, "live_order_created": False}
