import pytest

from aashu_quantum.quant.backtest import run_backtest


def bars(opens, closes=None):
    closes = closes or opens
    return [
        {"timestamp": f"2026-01-01T00:{i:02d}:00+00:00",
         "open": op, "high": max(op, cl) + 1,
         "low": min(op, cl) - 1, "close": cl}
        for i, (op, cl) in enumerate(zip(opens, closes))
    ]


def test_backtest_executes_signal_on_next_bar_open_and_charges_costs():
    data = bars([100, 100, 110], [100, 105, 110])
    result = run_backtest(data, lambda history: 1 if len(history) == 1 else 0,
                          initial_cash=1000, fee_rate=0.01, slippage_rate=0)
    assert result["trades"][0]["timestamp"] == data[1]["timestamp"]
    assert result["trades"][0]["side"] == "BUY"
    assert result["trades"][0]["fee"] == pytest.approx(1)
    assert result["trades"][1]["side"] == "SELL"
    assert result["trades"][1]["fee"] == pytest.approx(1.1)
    assert result["total_fees"] == pytest.approx(2.1)
    assert result["live_orders_enabled"] is False


def test_strategy_only_receives_past_bars():
    seen_lengths = []
    data = bars([10, 11, 12, 13])
    def strategy(history):
        seen_lengths.append(len(history))
        return 0
    run_backtest(data, strategy)
    assert seen_lengths == [1, 2, 3]


def test_max_drawdown_is_reported():
    data = bars([100, 100, 80], [100, 100, 80])
    result = run_backtest(data, lambda history: 1 if len(history) == 1 else 0,
                          fee_rate=0, slippage_rate=0)
    assert result["max_drawdown_pct"] > 0


def test_rejects_invalid_strategy_output():
    with pytest.raises(ValueError):
        run_backtest(bars([10, 11]), lambda history: 2)


def test_rejects_out_of_order_bars():
    data = bars([10, 11])
    data[1]["timestamp"] = data[0]["timestamp"]
    with pytest.raises(ValueError):
        run_backtest(data, lambda history: 0)


def test_rejects_negative_costs():
    with pytest.raises(ValueError):
        run_backtest(bars([10, 11]), lambda history: 0, fee_rate=-0.1)
