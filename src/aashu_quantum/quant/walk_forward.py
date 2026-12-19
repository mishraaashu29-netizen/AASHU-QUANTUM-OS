"""Walk-forward out-of-sample evaluation with causal next-bar execution."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from math import sqrt
from typing import Any, Callable

from aashu_quantum.data.quality import validate_candles
from aashu_quantum.features.indicators import ema
from aashu_quantum.quant.backtest import run_backtest

SignalFunction = Callable[[Sequence[Mapping[str, Any]]], int]


def ema_crossover_signal(
    history: Sequence[Mapping[str, Any]], *, fast_period: int = 20, slow_period: int = 50
) -> int:
    """Return a simple EMA trend position using only the supplied history."""
    for name, value in (("fast_period", fast_period), ("slow_period", slow_period)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 2:
            raise ValueError(f"{name} must be an integer of at least 2")
    if fast_period >= slow_period:
        raise ValueError("fast_period must be less than slow_period")
    if len(history) < slow_period:
        return 0
    closes = [float(row["close"]) for row in history]
    fast = ema(closes, fast_period)[-1]
    slow = ema(closes, slow_period)[-1]
    if fast is None or slow is None:
        return 0
    return 1 if fast > slow else -1 if fast < slow else 0


def run_walk_forward(
    candles: Sequence[Mapping[str, Any]],
    strategy: SignalFunction,
    *,
    train_size: int,
    test_size: int,
    step_size: int | None = None,
    initial_cash: float = 100_000.0,
    fee_rate: float = 0.0005,
    slippage_rate: float = 0.0005,
) -> dict[str, Any]:
    """Evaluate sequential test windows; each signal sees only bars before its fill."""
    for name, value in (("train_size", train_size), ("test_size", test_size)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    step = test_size if step_size is None else step_size
    if isinstance(step, bool) or not isinstance(step, int) or step < 1:
        raise ValueError("step_size must be a positive integer")
    if not callable(strategy):
        raise ValueError("strategy must be callable")

    rows = validate_candles(candles)["candles"]
    if train_size < 2:
        raise ValueError("train_size must be at least 2")
    if len(rows) <= train_size:
        raise ValueError("candles must extend beyond the training window")

    folds: list[dict[str, Any]] = []
    start = train_size
    while start < len(rows):
        end = min(start + test_size, len(rows))
        # Include the final training bar as a non-traded warm-up anchor. The
        # backtester evaluates signals before each subsequent test-bar open.
        context = rows[: start - 1]
        test_with_anchor = rows[start - 1 : end]

        def contextual_strategy(history: Sequence[Mapping[str, Any]]) -> int:
            return strategy(tuple(context) + tuple(history))

        result = run_backtest(
            test_with_anchor,
            contextual_strategy,
            initial_cash=initial_cash,
            fee_rate=fee_rate,
            slippage_rate=slippage_rate,
        )
        # Passive long-only benchmark: buy at the first test bar open and
        # mark at the final test bar close, using the same fee/slippage rates.
        first_test_open = float(rows[start]["open"])
        last_test_close = float(rows[end - 1]["close"])
        benchmark_fill = first_test_open * (1 + slippage_rate)
        benchmark_quantity = initial_cash / (benchmark_fill * (1 + fee_rate))
        benchmark_cash = initial_cash - benchmark_quantity * benchmark_fill * (1 + fee_rate)
        benchmark_equity = benchmark_cash + benchmark_quantity * last_test_close
        benchmark_return_pct = (benchmark_equity - initial_cash) / initial_cash * 100.0
        benchmark_peak = float(initial_cash)
        benchmark_max_drawdown = 0.0
        for benchmark_row in rows[start:end]:
            marked_equity = benchmark_cash + benchmark_quantity * float(benchmark_row["close"])
            benchmark_peak = max(benchmark_peak, marked_equity)
            if benchmark_peak > 0:
                benchmark_max_drawdown = max(
                    benchmark_max_drawdown,
                    (benchmark_peak - marked_equity) / benchmark_peak,
                )

        folds.append({
            "fold": len(folds) + 1,
            "train_start": rows[0]["timestamp"],
            "train_end": rows[start - 1]["timestamp"],
            "test_start": rows[start]["timestamp"],
            "test_end": rows[end - 1]["timestamp"],
            "test_candle_count": end - start,
            "return_pct": result["return_pct"],
            "buy_hold_return_pct": benchmark_return_pct,
            "buy_hold_max_drawdown_pct": benchmark_max_drawdown * 100.0,
            "excess_return_vs_buy_hold_pct": result["return_pct"] - benchmark_return_pct,
            "max_drawdown_pct": result["max_drawdown_pct"],
            "drawdown_advantage_vs_buy_hold_pct": benchmark_max_drawdown * 100.0 - result["max_drawdown_pct"],
            "net_pnl": result["net_pnl"],
            "trade_count": result["trade_count"],
            "total_fees": result["total_fees"],
            "estimated_slippage_cost": result["estimated_slippage_cost"],
            "open_position": result["open_position"],
        })
        start += step

    if not folds:
        raise ValueError("no out-of-sample folds could be created")
    returns = [fold["return_pct"] for fold in folds]
    benchmark_returns = [fold["buy_hold_return_pct"] for fold in folds]
    excess_returns = [fold["excess_return_vs_buy_hold_pct"] for fold in folds]
    sorted_excess_returns = sorted(excess_returns)
    middle = len(sorted_excess_returns) // 2
    median_excess_return = (
        sorted_excess_returns[middle]
        if len(sorted_excess_returns) % 2
        else (sorted_excess_returns[middle - 1] + sorted_excess_returns[middle]) / 2
    )
    positive_excess_count = sum(value > 0 for value in excess_returns)
    negative_excess_count = sum(value < 0 for value in excess_returns)
    flat_excess_count = sum(value == 0 for value in excess_returns)
    excess_mean = sum(excess_returns) / len(excess_returns)
    excess_stddev = sqrt(
        sum((value - excess_mean) ** 2 for value in excess_returns) / len(excess_returns)
    )
    # Downside deviation is measured against a zero-excess target. Positive
    # folds contribute zero; negative folds contribute their squared shortfall.
    downside_excess_deviation = sqrt(
        sum(min(value, 0.0) ** 2 for value in excess_returns) / len(excess_returns)
    )
    positive_excess_returns = [value for value in excess_returns if value > 0]
    negative_excess_returns = [value for value in excess_returns if value < 0]
    longest_underperformance_streak = 0
    current_underperformance_streak = 0
    for value in excess_returns:
        if value < 0:
            current_underperformance_streak += 1
            longest_underperformance_streak = max(
                longest_underperformance_streak, current_underperformance_streak
            )
        else:
            current_underperformance_streak = 0
    return {
        "mode": "WALK_FORWARD_BACKTEST_ONLY",
        "fold_count": len(folds),
        "train_size": train_size,
        "test_size": test_size,
        "step_size": step,
        "average_fold_return_pct": sum(returns) / len(returns),
        "average_buy_hold_return_pct": sum(benchmark_returns) / len(benchmark_returns),
        "average_excess_return_vs_buy_hold_pct": sum(excess_returns) / len(excess_returns),
        "positive_excess_fold_count": positive_excess_count,
        "negative_excess_fold_count": negative_excess_count,
        "flat_excess_fold_count": flat_excess_count,
        "positive_excess_fold_ratio": positive_excess_count / len(excess_returns),
        "median_excess_return_vs_buy_hold_pct": median_excess_return,
        "worst_excess_return_vs_buy_hold_pct": min(excess_returns),
        "excess_return_stddev_pct": excess_stddev,
        "downside_excess_deviation_pct": downside_excess_deviation,
        "average_positive_excess_return_pct": (
            sum(positive_excess_returns) / len(positive_excess_returns)
            if positive_excess_returns else 0.0
        ),
        "average_negative_excess_return_pct": (
            sum(negative_excess_returns) / len(negative_excess_returns)
            if negative_excess_returns else 0.0
        ),
        "longest_consecutive_underperforming_fold_count": longest_underperformance_streak,
        "median_fold_return_pct": sorted(returns)[len(returns) // 2] if len(returns) % 2 else (sorted(returns)[len(returns) // 2 - 1] + sorted(returns)[len(returns) // 2]) / 2,
        "positive_fold_count": sum(value > 0 for value in returns),
        "negative_fold_count": sum(value < 0 for value in returns),
        "flat_fold_count": sum(value == 0 for value in returns),
        "positive_fold_ratio": sum(value > 0 for value in returns) / len(returns),
        "worst_fold_return_pct": min(returns),
        "worst_fold_drawdown_pct": max(fold["max_drawdown_pct"] for fold in folds),
        "worst_buy_hold_drawdown_pct": max(fold["buy_hold_max_drawdown_pct"] for fold in folds),
        "average_drawdown_advantage_vs_buy_hold_pct": sum(fold["drawdown_advantage_vs_buy_hold_pct"] for fold in folds) / len(folds),
        "folds_with_lower_drawdown_than_buy_hold_count": sum(fold["drawdown_advantage_vs_buy_hold_pct"] > 0 for fold in folds),
        "total_trade_count": sum(fold["trade_count"] for fold in folds),
        "total_fees": sum(fold["total_fees"] for fold in folds),
        "folds": folds,
        "data_kind": "USER_SUPPLIED_UNVERIFIED_CANDLES",
        "live_verified": False,
        "live_orders_enabled": False,
        "orders_created": False,
        "disclaimer": "Out-of-sample historical simulation is not a prediction or evidence of future profitability. Folds reset to the same initial cash and may overlap when step_size is smaller than test_size. Buy-and-hold is a simple long-only benchmark, not a risk-matched portfolio; comparisons do not account for dividends, funding or borrow costs.",
    }
