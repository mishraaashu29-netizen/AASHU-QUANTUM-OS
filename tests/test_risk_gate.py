from aashu_quantum.risk.gate import (
    PaperOrderRequest, RiskLimits, evaluate_paper_order,
)


def request(**changes):
    values = dict(symbol="DEMO", side="BUY", quantity=2,
                  reference_price=100, stop_price=99)
    values.update(changes)
    return PaperOrderRequest(**values)


def test_approves_valid_paper_order_without_live_execution():
    result = evaluate_paper_order(request())
    assert result["approved"] is True
    assert result["mode"] == "PAPER_ONLY"
    assert result["live_order_created"] is False


def test_kill_switch_blocks_order():
    result = evaluate_paper_order(request(), RiskLimits(kill_switch=True))
    assert result["approved"] is False
    assert result["reason"] == "KILL_SWITCH_ACTIVE"


def test_rejects_order_over_notional_limit():
    result = evaluate_paper_order(request(quantity=200))
    assert result["reason"] == "MAX_ORDER_NOTIONAL_EXCEEDED"


def test_rejects_order_over_risk_limit():
    result = evaluate_paper_order(request(stop_price=95))
    assert result["reason"] == "PER_TRADE_RISK_LIMIT_EXCEEDED"


def test_rejects_wrong_side_stop():
    result = evaluate_paper_order(request(stop_price=101))
    assert result["reason"] == "BUY_STOP_MUST_BE_BELOW_REFERENCE"
