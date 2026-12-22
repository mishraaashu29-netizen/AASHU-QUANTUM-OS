"""Small event-driven OHLC backtester with next-bar-open execution.

A strategy callback sees only candles strictly before the current execution
bar. It returns a target position in {-1, 0, 1}. Orders are filled at the
current bar open with configurable adverse slippage and proportional fees.
This is a research simulator, not a broker or live trading interface.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from typing import Any

SignalFunction = Callable[[Sequence[Mapping[str, Any]]], int]


def _number(row: Mapping[str, Any], key: str, index: int) -> float:
    try:
        value = float(row[key])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"candle {index} requires numeric {key}") from exc
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"candle {index} {key} must be finite and positive")
    return value


def run_backtest(
    candles: Sequence[Mapping[str, Any]],
    strategy: SignalFunction,
    *,
    initial_cash: float = 100_000.0,
    fee_rate: float = 0.0005,
    slippage_rate: float = 0.0005,
) -> dict[str, Any]:
    """Run a long/short/flat target-position strategy with causal execution."""
    if len(candles) < 2:
        raise ValueError("at least two candles are required")
    for name, value in (("initial_cash", initial_cash), ("fee_rate", fee_rate),
                        ("slippage_rate", slippage_rate)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{name} must be finite and numeric")
    if initial_cash <= 0 or fee_rate < 0 or slippage_rate < 0 or fee_rate >= 1 or slippage_rate >= 1:
        raise ValueError("invalid cash, fee or slippage configuration")

    normalized: list[dict[str, Any]] = []
    previous_stamp: str | None = None
    for i, row in enumerate(candles):
        if not isinstance(row, Mapping):
            raise ValueError(f"candle {i} must be an object")
        stamp = row.get("timestamp")
        if not isinstance(stamp, str) or not stamp:
            raise ValueError(f"candle {i} requires timestamp")
        if previous_stamp is not None and stamp <= previous_stamp:
            raise ValueError("timestamps must be strictly increasing")
        previous_stamp = stamp
        item = {"timestamp": stamp}
        for key in ("open", "high", "low", "close"):
            item[key] = _number(row, key, i)
        # Preserve optional volume for volume-aware strategies. The generic
        # simulator does not require it, but must not silently discard it.
        if "volume" in row:
            try:
                volume = float(row["volume"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"candle {i} volume must be numeric") from exc
            if not math.isfinite(volume) or volume < 0:
                raise ValueError(f"candle {i} volume must be finite and non-negative")
            item["volume"] = volume
        if item["high"] < max(item["open"], item["low"], item["close"]):
            raise ValueError(f"candle {i} has inconsistent high")
        if item["low"] > min(item["open"], item["high"], item["close"]):
            raise ValueError(f"candle {i} has inconsistent low")
        normalized.append(item)

    cash = float(initial_cash)
    position = 0
    entry_price: float | None = None
    equity_curve = [{"timestamp": normalized[0]["timestamp"], "equity": cash}]
    trades: list[dict[str, Any]] = []
    total_fees = 0.0
    total_slippage = 0.0

    for i in range(1, len(normalized)):
        history = tuple(normalized[:i])
        target = strategy(history)
        if isinstance(target, bool) or target not in (-1, 0, 1):
            raise ValueError(f"strategy returned invalid target position at bar {i}")
        target = int(target)
        delta = target - position
        bar = normalized[i]
        fill = bar["open"] * (1 + slippage_rate if delta > 0 else 1 - slippage_rate)
        if delta:
            # One unit per position step keeps the first implementation explicit.
            quantity = abs(delta)
            fee = quantity * fill * fee_rate
            cash -= delta * fill + fee
            total_fees += fee
            total_slippage += quantity * bar["open"] * slippage_rate
            trades.append({
                "timestamp": bar["timestamp"], "side": "BUY" if delta > 0 else "SELL",
                "quantity": quantity, "fill_price": fill, "fee": fee,
                "position_after": target,
            })
            position = target
            entry_price = fill if target else None

        # Mark at close; cash plus signed position market value.
        equity = cash + position * bar["close"]
        equity_curve.append({"timestamp": bar["timestamp"], "equity": equity})

    final_equity = equity_curve[-1]["equity"]
    peak = float(initial_cash)
    max_drawdown = 0.0
    for point in equity_curve:
        peak = max(peak, point["equity"])
        if peak > 0:
            max_drawdown = max(max_drawdown, (peak - point["equity"]) / peak)

    closed_pnl = final_equity - initial_cash
    return {
        "mode": "BACKTEST_ONLY",
        "initial_cash": float(initial_cash),
        "final_equity": final_equity,
        "net_pnl": closed_pnl,
        "return_pct": closed_pnl / initial_cash * 100.0,
        "max_drawdown_pct": max_drawdown * 100.0,
        "trade_count": len(trades),
        "total_fees": total_fees,
        "estimated_slippage_cost": total_slippage,
        "open_position": position,
        "trades": trades,
        "equity_curve": equity_curve,
        "execution_assumption": "signals use prior bars; fills occur at next bar open with adverse slippage",
        "live_orders_enabled": False,
    }
