import math

from aashu_quantum.risk.sizing import calculate_position_size


def test_size_is_bounded_by_equity_risk_and_notional():
    result = calculate_position_size(
        equity=100_000, entry_price=100, stop_price=98, side="BUY",
        risk_fraction=0.01, max_notional=10_000,
    )
    assert result["approved"] is True
    assert result["quantity"] == 50
    assert result["estimated_risk"] == 100
    assert result["notional"] == 5_000
    assert result["live_verified"] is False
    assert result["live_order_created"] is False


def test_notional_cap_can_be_the_binding_limit():
    result = calculate_position_size(
        equity=1_000_000, entry_price=100, stop_price=99, side="BUY",
        risk_fraction=0.01, max_notional=2_500,
    )
    assert result["quantity"] == 25
    assert result["notional"] == 2_500


def test_fractional_quantity_step_rounds_down():
    result = calculate_position_size(
        equity=1_000, entry_price=100, stop_price=99, side="BUY",
        risk_fraction=0.01, max_notional=10_000, quantity_step=0.001,
    )
    assert result["quantity"] == 0.1


def test_sell_stop_must_be_above_entry():
    result = calculate_position_size(
        equity=10_000, entry_price=100, stop_price=99, side="SELL",
    )
    assert result["reason"] == "SELL_STOP_MUST_BE_ABOVE_ENTRY"


def test_tiny_risk_budget_fails_closed_for_whole_unit():
    result = calculate_position_size(
        equity=10, entry_price=100, stop_price=99, side="BUY",
        risk_fraction=0.001, quantity_step=1,
    )
    assert result["reason"] == "RISK_BUDGET_TOO_SMALL_FOR_QUANTITY_STEP"


def test_invalid_inputs_fail_closed():
    for value in (True, float("nan"), float("inf"), 0, -1):
        result = calculate_position_size(
            equity=value, entry_price=100, stop_price=99, side="BUY",
        )
        assert result["approved"] is False


def test_risk_fraction_is_bounded():
    result = calculate_position_size(
        equity=10_000, entry_price=100, stop_price=99, side="BUY",
        risk_fraction=0.03,
    )
    assert result["reason"] == "RISK_FRACTION_OUT_OF_RANGE"
