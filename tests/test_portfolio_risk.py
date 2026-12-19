from aashu_quantum.risk.gate import PaperOrderRequest
from aashu_quantum.risk.portfolio import evaluate_portfolio_order
from aashu_quantum.quant.paper_execution import execute_paper_order


def order(**changes):
    values = dict(symbol="DEMO", side="BUY", quantity=2, reference_price=100, stop_price=99)
    values.update(changes)
    return PaperOrderRequest(**values)


def account(**changes):
    values = dict(cash=10000.0, equity=10000.0, day_start_equity=10000.0,
                  peak_equity=10000.0, gross_exposure=0.0, positions={},
                  kill_switch=False, fees_paid=0.0)
    values.update(changes)
    return values


def test_valid_order_is_simulated_and_account_updated():
    result = execute_paper_order(order(), account())
    assert result["executed"] is True and result["mode"] == "PAPER_ONLY"
    assert result["account"]["positions"]["DEMO"] == 2
    assert result["live_order_created"] is False


def test_kill_switch_blocks_order():
    assert evaluate_portfolio_order(order(), account(kill_switch=True))["reason"] == "KILL_SWITCH_ACTIVE"


def test_daily_loss_limit_blocks_order():
    assert evaluate_portfolio_order(order(), account(equity=9690))["reason"] == "DAILY_LOSS_LIMIT_REACHED"


def test_drawdown_limit_blocks_order():
    result = evaluate_portfolio_order(
        order(), account(equity=8990, day_start_equity=8990, peak_equity=10000)
    )
    assert result["reason"] == "MAX_DRAWDOWN_LIMIT_REACHED"


def test_gross_exposure_limit_blocks_order():
    result = evaluate_portfolio_order(order(quantity=100), account(), max_gross_exposure_fraction=0.5)
    assert result["reason"] == "MAX_GROSS_EXPOSURE_EXCEEDED"


def test_existing_per_trade_risk_gate_still_applies():
    assert evaluate_portfolio_order(order(stop_price=95), account())["reason"] == "PER_TRADE_RISK_LIMIT_EXCEEDED"


def test_rejected_order_does_not_mutate_account():
    original = account(kill_switch=True)
    result = execute_paper_order(order(), original)
    assert result["executed"] is False and original["cash"] == 10000 and original["positions"] == {}


def test_insufficient_cash_rejects_buy_without_mutation():
    original = account(cash=100.0)
    result = execute_paper_order(order(), original)
    assert result["executed"] is False
    assert result["reason"] == "INSUFFICIENT_CASH"
    assert original["cash"] == 100.0 and original["positions"] == {}


def test_invalid_position_quantity_rejected():
    result = execute_paper_order(order(), account(positions={"DEMO": float("nan")}))
    assert result["executed"] is False
    assert result["reason"] == "INVALID_ACCOUNT_POSITIONS"


def test_invalid_fee_ledger_rejected():
    result = execute_paper_order(order(), account(fees_paid=float("inf")))
    assert result["executed"] is False
    assert result["reason"] == "INVALID_ACCOUNT_BALANCE"


def test_updated_account_does_not_mutate_input_positions():
    original_positions = {"OTHER": 1.0}
    original = account(positions=original_positions)
    result = execute_paper_order(order(), original)
    assert result["executed"] is True
    assert original_positions == {"OTHER": 1.0}
    assert result["account"]["positions"] == {"OTHER": 1.0, "DEMO": 2.0}


def test_position_assessment_calculates_aggregate_stop_risk():
    from aashu_quantum.risk.portfolio import assess_portfolio_positions
    result = assess_portfolio_positions(equity=10000, positions=[
        {"symbol": "AAA", "quantity": 10, "mark_price": 100, "stop_price": 95},
        {"symbol": "BBB", "quantity": 5, "mark_price": 100, "stop_price": 90},
    ])
    assert result["status"] == "WITHIN_LIMITS"
    assert result["gross_exposure"] == 1500
    assert result["total_estimated_stop_risk"] == 100
    assert result["live_verified"] is False and result["orders_created"] is False


def test_position_assessment_flags_concentration_and_total_risk():
    from aashu_quantum.risk.portfolio import assess_portfolio_positions
    result = assess_portfolio_positions(equity=1000, positions=[
        {"symbol": "AAA", "quantity": 20, "mark_price": 100, "stop_price": 90},
    ])
    assert result["status"] == "LIMIT_BREACH"
    assert "GROSS_EXPOSURE_LIMIT" in result["breaches"]
    assert "SINGLE_POSITION_LIMIT:AAA" in result["breaches"]


def test_position_assessment_withholds_total_risk_if_stop_missing():
    from aashu_quantum.risk.portfolio import assess_portfolio_positions
    result = assess_portfolio_positions(equity=10000, positions=[
        {"symbol": "AAA", "quantity": 1, "mark_price": 100},
    ])
    assert result["status"] == "INCOMPLETE"
    assert result["missing_stop_symbols"] == ["AAA"]
    assert result["total_estimated_stop_risk"] is None


def test_position_assessment_rejects_invalid_and_duplicate_positions():
    import pytest
    from aashu_quantum.risk.portfolio import assess_portfolio_positions
    with pytest.raises(ValueError):
        assess_portfolio_positions(equity=10000, positions=[
            {"symbol": "AAA", "quantity": 1, "mark_price": 100, "stop_price": 100},
        ])
    with pytest.raises(ValueError):
        assess_portfolio_positions(equity=10000, positions=[
            {"symbol": "AAA", "quantity": 1, "mark_price": 100},
            {"symbol": "AAA", "quantity": 2, "mark_price": 100},
        ])
