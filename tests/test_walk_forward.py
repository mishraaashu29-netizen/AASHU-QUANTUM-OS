import pytest

from aashu_quantum.quant.walk_forward import ema_crossover_signal, run_walk_forward


def bars(count=100):
    result = []
    for index in range(count):
        close = 100 + index * 0.15 + (index % 7) * 0.08
        result.append({
            "timestamp": f"2026-01-{1 + index // 24:02d}T{index % 24:02d}:00:00+00:00",
            "open": close - 0.05,
            "high": close + 0.3,
            "low": close - 0.3,
            "close": close,
            "volume": 10,
        })
    return result


def test_walk_forward_uses_sequential_out_of_sample_folds():
    result = run_walk_forward(
        bars(), lambda history: 1 if len(history) >= 50 else 0,
        train_size=60, test_size=15,
    )
    assert result["fold_count"] == 3
    assert result["folds"][0]["train_end"] < result["folds"][0]["test_start"]
    assert result["folds"][0]["test_candle_count"] == 15
    assert result["folds"][-1]["test_candle_count"] == 10
    assert result["live_verified"] is False
    assert result["orders_created"] is False
    assert result["positive_fold_count"] + result["negative_fold_count"] + result["flat_fold_count"] == 3
    assert 0 <= result["positive_fold_ratio"] <= 1
    assert isinstance(result["median_fold_return_pct"], float)


def test_strategy_never_sees_current_or_future_test_bar():
    data = bars(90)
    seen = []
    def strategy(history):
        seen.append(history[-1]["timestamp"])
        return 0
    result = run_walk_forward(data, strategy, train_size=60, test_size=10)
    assert result["fold_count"] == 3
    assert seen[0] == data[59]["timestamp"]
    assert seen[1] == data[60]["timestamp"]
    assert seen[2] == data[61]["timestamp"]


def test_walk_forward_supports_explicit_rolling_step():
    result = run_walk_forward(bars(100), lambda history: 0,
                              train_size=60, test_size=20, step_size=10)
    assert result["fold_count"] == 4
    assert result["folds"][0]["test_start"] == bars(100)[60]["timestamp"]
    assert result["folds"][1]["test_start"] == bars(100)[70]["timestamp"]
    assert result["folds"][2]["test_start"] == bars(100)[80]["timestamp"]
    assert result["folds"][3]["test_start"] == bars(100)[90]["timestamp"]


def test_ema_crossover_waits_until_slow_lookback_exists():
    assert ema_crossover_signal(bars(49), fast_period=10, slow_period=50) == 0
    assert ema_crossover_signal(bars(60), fast_period=10, slow_period=50) in (-1, 0, 1)


@pytest.mark.parametrize("train,test,step", [(1, 5, None), (10, 0, None), (10, 5, 0), (True, 5, None)])
def test_walk_forward_rejects_invalid_window_sizes(train, test, step):
    with pytest.raises(ValueError):
        run_walk_forward(bars(40), lambda history: 0,
                         train_size=train, test_size=test, step_size=step)


def test_walk_forward_requires_out_of_sample_data():
    with pytest.raises(ValueError):
        run_walk_forward(bars(20), lambda history: 0, train_size=20, test_size=5)


def test_ema_crossover_rejects_invalid_periods():
    with pytest.raises(ValueError):
        ema_crossover_signal(bars(), fast_period=50, slow_period=20)


def test_walk_forward_reports_fee_aware_buy_hold_benchmark():
    data = bars(90)
    test_closes = [109.0, 105.0, 100.0, 95.0, 102.0, 108.0, 110.0, 111.0, 112.0, 113.0]
    for index, close in enumerate(test_closes, start=60):
        data[index]["close"] = close
        data[index]["high"] = max(data[index]["open"], close) + 0.3
        data[index]["low"] = min(data[index]["open"], close) - 0.3
    result = run_walk_forward(
        data, lambda history: 0, train_size=60, test_size=10,
        initial_cash=100_000, fee_rate=0.001, slippage_rate=0.001,
    )
    fold = result["folds"][0]
    first_open = data[60]["open"]
    last_close = data[69]["close"]
    fill = first_open * 1.001
    quantity = 100_000 / (fill * 1.001)
    expected_equity = 100_000 - quantity * fill * 1.001 + quantity * last_close
    expected_return = (expected_equity - 100_000) / 100_000 * 100
    assert fold["buy_hold_return_pct"] == pytest.approx(expected_return)
    benchmark_cash = 100_000 - quantity * fill * 1.001
    marked_equities = [benchmark_cash + quantity * close for close in test_closes]
    peak = 100_000
    expected_drawdown = 0.0
    for equity in marked_equities:
        peak = max(peak, equity)
        expected_drawdown = max(expected_drawdown, (peak - equity) / peak)
    assert fold["buy_hold_max_drawdown_pct"] == pytest.approx(expected_drawdown * 100)
    assert result["worst_buy_hold_drawdown_pct"] >= fold["buy_hold_max_drawdown_pct"]
    assert fold["excess_return_vs_buy_hold_pct"] == pytest.approx(
        fold["return_pct"] - expected_return
    )
    assert result["average_buy_hold_return_pct"] == pytest.approx(
        sum(item["buy_hold_return_pct"] for item in result["folds"]) / 3
    )
    assert result["average_excess_return_vs_buy_hold_pct"] == pytest.approx(
        sum(item["excess_return_vs_buy_hold_pct"] for item in result["folds"]) / 3
    )
    assert 0 <= result["positive_excess_fold_count"] <= result["fold_count"]
    assert fold["drawdown_advantage_vs_buy_hold_pct"] == pytest.approx(
        fold["buy_hold_max_drawdown_pct"] - fold["max_drawdown_pct"]
    )
    assert result["average_drawdown_advantage_vs_buy_hold_pct"] == pytest.approx(
        sum(item["drawdown_advantage_vs_buy_hold_pct"] for item in result["folds"]) / 3
    )
    assert 0 <= result["folds_with_lower_drawdown_than_buy_hold_count"] <= result["fold_count"]

def test_drawdown_advantage_counts_only_folds_with_lower_strategy_drawdown():
    data = bars(70)
    declining_closes = [109.0, 106.0, 102.0, 98.0, 95.0, 94.0, 93.0, 92.0, 91.0, 90.0]
    for index, close in enumerate(declining_closes, start=60):
        data[index]["close"] = close
        data[index]["high"] = max(data[index]["open"], close) + 0.3
        data[index]["low"] = min(data[index]["open"], close) - 0.3

    result = run_walk_forward(
        data, lambda history: 0, train_size=60, test_size=10,
        initial_cash=100_000, fee_rate=0.0, slippage_rate=0.0,
    )

    fold = result["folds"][0]
    assert result["fold_count"] == 1
    assert fold["max_drawdown_pct"] == pytest.approx(0.0)
    assert fold["buy_hold_max_drawdown_pct"] > 0.0
    assert fold["drawdown_advantage_vs_buy_hold_pct"] == pytest.approx(
        fold["buy_hold_max_drawdown_pct"]
    )
    assert result["average_drawdown_advantage_vs_buy_hold_pct"] == pytest.approx(
        fold["buy_hold_max_drawdown_pct"]
    )
    assert result["folds_with_lower_drawdown_than_buy_hold_count"] == 1

 
def test_walk_forward_reports_excess_return_consistency_metrics():
    result = run_walk_forward(
        bars(100), lambda history: 0,
        train_size=60, test_size=15,
    )
    excess = [fold["excess_return_vs_buy_hold_pct"] for fold in result["folds"]]
    ordered = sorted(excess)
    expected_median = ordered[len(ordered) // 2]
    assert result["median_excess_return_vs_buy_hold_pct"] == pytest.approx(expected_median)
    assert result["worst_excess_return_vs_buy_hold_pct"] == pytest.approx(min(excess))
    assert result["positive_excess_fold_count"] == sum(value > 0 for value in excess)
    assert result["negative_excess_fold_count"] == sum(value < 0 for value in excess)
    assert result["flat_excess_fold_count"] == sum(value == 0 for value in excess)
    assert (result["positive_excess_fold_count"] + result["negative_excess_fold_count"]
            + result["flat_excess_fold_count"]) == result["fold_count"]
    assert result["positive_excess_fold_ratio"] == pytest.approx(
        result["positive_excess_fold_count"] / result["fold_count"]
    )

 
def test_walk_forward_reports_excess_dispersion_and_underperformance_streak():
    # Deterministic flat strategy gives a reproducible negative benchmark-relative
    # excess on rising test windows, so the longest streak spans all folds.
    result = run_walk_forward(
        bars(100), lambda history: 0,
        train_size=60, test_size=10,
    )
    excess = [fold["excess_return_vs_buy_hold_pct"] for fold in result["folds"]]
    mean = sum(excess) / len(excess)
    expected_stddev = (sum((value - mean) ** 2 for value in excess) / len(excess)) ** 0.5
    assert result["excess_return_stddev_pct"] == pytest.approx(expected_stddev)
    expected_streak = 0
    current = 0
    for value in excess:
        current = current + 1 if value < 0 else 0
        expected_streak = max(expected_streak, current)
    assert result["longest_consecutive_underperforming_fold_count"] == expected_streak
    assert result["longest_consecutive_underperforming_fold_count"] <= result["fold_count"]



def test_walk_forward_reports_downside_excess_and_conditional_averages():
    data = bars(100)
    # Force varied benchmark-relative outcomes across folds using a flat
    # strategy and alternating benchmark price paths.
    for start, closes in (
        (60, [100.0, 98.0, 96.0, 94.0, 92.0, 90.0, 89.0, 88.0, 87.0, 86.0]),
        (70, [100.0, 102.0, 104.0, 106.0, 108.0, 110.0, 112.0, 114.0, 116.0, 118.0]),
        (80, [100.0, 99.0, 98.0, 97.0, 96.0, 95.0, 94.0, 93.0, 92.0, 91.0]),
        (90, [100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0]),
    ):
        for index, close in enumerate(closes, start=start):
            data[index]["close"] = close
            data[index]["high"] = max(data[index]["open"], close) + 0.3
            data[index]["low"] = min(data[index]["open"], close) - 0.3

    result = run_walk_forward(
        data, lambda history: 0, train_size=60, test_size=10,
        fee_rate=0.0, slippage_rate=0.0,
    )
    excess = [fold["excess_return_vs_buy_hold_pct"] for fold in result["folds"]]
    expected_downside = (
        sum(min(value, 0.0) ** 2 for value in excess) / len(excess)
    ) ** 0.5
    positive = [value for value in excess if value > 0]
    negative = [value for value in excess if value < 0]
    assert result["downside_excess_deviation_pct"] == pytest.approx(expected_downside)
    assert result["average_positive_excess_return_pct"] == pytest.approx(
        sum(positive) / len(positive) if positive else 0.0
    )
    assert result["average_negative_excess_return_pct"] == pytest.approx(
        sum(negative) / len(negative) if negative else 0.0
    )
