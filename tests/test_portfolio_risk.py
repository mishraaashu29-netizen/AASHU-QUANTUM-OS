from aashu_quantum.risk.gate import PaperOrderRequest
from aashu_quantum.risk.portfolio import evaluate_portfolio_order
from aashu_quantum.quant.paper_execution import execute_paper_order

def order(**changes):
    values = dict(symbol="DEMO", side="BUY", quantity=2, reference_price=100, stop_price=99); values.update(changes); return PaperOrderRequest(**values)

def account(**changes):
    values = dict(cash=10000.0, equity=10000.0, day_start_equity=10000.0, peak_equity=10000.0, gross_exposure=0.0, positions={}, kill_switch=False, fees_paid=0.0); values.update(changes); return values

def test_valid_order_is_simulated_and_account_updated():
    result = execute_paper_order(order(), account())
    assert result["executed"] is True and result["mode"] == "PAPER_ONLY"
    assert result["account"]["positions"]["DEMO"] == 2 and result["live_order_created"] is False

def test_kill_switch_blocks_order():
    assert evaluate_portfolio_order(order(), account(kill_switch=True))["reason"] == "KILL_SWITCH_ACTIVE"

def test_daily_loss_limit_blocks_order():
    assert evaluate_portfolio_order(order(), account(equity=9690))["reason"] == "DAILY_LOSS_LIMIT_REACHED"

def test_drawdown_limit_blocks_order():
    assert evaluate_portfolio_order(order(), account(equity=8990, peak_equity=10000))["reason"] == "MAX_DRAWDOWN_LIMIT_REACHED"

def test_gross_exposure_limit_blocks_order():
    result = evaluate_portfolio_order(order(quantity=100), account(), max_gross_exposure_fraction=0.5)
    assert result["reason"] == "MAX_GROSS_EXPOSURE_EXCEEDED"

def test_existing_per_trade_risk_gate_still_applies():
    assert evaluate_portfolio_order(order(stop_price=95), account())["reason"] == "PER_TRADE_RISK_LIMIT_EXCEEDED"

def test_rejected_order_does_not_mutate_account():
    original = account(kill_switch=True); result = execute_paper_order(order(), original)
    assert result["executed"] is False and original["cash"] == 10000 and original["positions"] == {}
