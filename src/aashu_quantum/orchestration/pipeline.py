"""Single-entry research orchestration across data, agents, risk and backtesting.

This module coordinates analysis only. It never creates or routes an order.
"""
from __future__ import annotations
from collections.abc import Callable, Mapping, Sequence
from typing import Any
from aashu_quantum.agents.council import analyze_market
from aashu_quantum.quant.backtest import run_backtest as execute_backtest
from aashu_quantum.risk.gate import PaperOrderRequest, RiskLimits
from aashu_quantum.risk.portfolio import evaluate_portfolio_order

_BLOCKING_DATA_STATES = {"NO_DATA", "STALE", "FUTURE_TIMESTAMP", "NOT_CONFIGURED"}

def run_research_pipeline(
    candles: Sequence[Mapping[str, Any]], *,
    source_status: Mapping[str, Any] | None = None,
    require_live_verified: bool = False,
    risk_request: PaperOrderRequest | None = None,
    account: Mapping[str, Any] | None = None,
    risk_limits: RiskLimits = RiskLimits(),
    include_backtest: bool = False,
    strategy: Callable[[Sequence[Mapping[str, Any]]], int] | None = None,
) -> dict[str, Any]:
    """Return an auditable report; risk evaluation and backtesting are opt-in."""
    if not isinstance(require_live_verified, bool) or not isinstance(include_backtest, bool):
        raise ValueError("pipeline flags must be boolean")
    if source_status is not None and not isinstance(source_status, Mapping):
        raise ValueError("source_status must be a mapping")
    if (risk_request is None) != (account is None):
        raise ValueError("risk_request and account must be supplied together")
    if include_backtest and not callable(strategy):
        raise ValueError("include_backtest requires an explicit strategy callback")
    if not include_backtest and strategy is not None:
        raise ValueError("strategy is only accepted when include_backtest is true")

    provenance = dict(source_status or {
        "status": "NOT_PROVIDED", "data_kind": "CALLER_SUPPLIED_UNVERIFIED",
        "live_verified": False,
    })
    state = provenance.get("status")
    live_verified = provenance.get("live_verified") is True
    blocked_reason = None
    if state in _BLOCKING_DATA_STATES:
        blocked_reason = f"DATA_{state}"
    elif require_live_verified and not live_verified:
        blocked_reason = "LIVE_VERIFICATION_REQUIRED"

    report: dict[str, Any] = {
        "mode": "RESEARCH_ORCHESTRATION",
        "data": {"status": state or "UNKNOWN",
                 "source": provenance.get("source", provenance.get("provider")),
                 "data_kind": provenance.get("data_kind", "UNSPECIFIED"),
                 "live_verified": live_verified, "candle_count": len(candles)},
        "decision": "WAIT", "research": None,
        "risk": {"status": "NOT_RUN", "approved": False, "live_order_created": False},
        "backtest": {"status": "NOT_RUN"}, "blocked_reason": blocked_reason,
        "live_orders_enabled": False, "paper_order_created": False,
    }
    if blocked_reason:
        report["pipeline_status"] = "BLOCKED"
        return report

    research = analyze_market(candles)
    report["research"] = research
    report["decision"] = research["decision"]
    report["pipeline_status"] = "COMPLETED"

    if risk_request is not None and account is not None:
        checked = evaluate_portfolio_order(risk_request, account, limits=risk_limits)
        report["risk"] = {
            "status": "APPROVED" if checked.get("approved") else "REJECTED",
            "approved": bool(checked.get("approved")), "reason": checked.get("reason"),
            "details": checked, "live_order_created": False,
        }
    if include_backtest:
        report["backtest"] = {
            "status": "COMPLETED", "results": execute_backtest(candles, strategy),
            "live_orders_enabled": False,
        }
    return report
