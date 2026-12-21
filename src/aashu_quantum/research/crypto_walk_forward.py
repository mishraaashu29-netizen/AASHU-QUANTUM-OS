"""Profile-specific BTC/ETH walk-forward backtesting.

Signals are evaluated causally on historical bars and filled by the shared
next-bar simulator. This module never creates paper-ledger or live orders.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from aashu_quantum.quant.walk_forward import run_walk_forward
from aashu_quantum.research.crypto_profiles import CRYPTO_TIMEFRAMES, get_crypto_profile
from aashu_quantum.research.crypto_strategy import analyze_crypto_symbol


def run_crypto_walk_forward(
    symbol: str,
    candles: Sequence[Mapping[str, Any]],
    *,
    timeframe: str,
    train_size: int,
    test_size: int,
    step_size: int | None = None,
    initial_cash: float = 100_000.0,
    fee_rate: float = 0.0005,
    slippage_rate: float = 0.0005,
) -> dict[str, Any]:
    """Run an out-of-sample simulation using only the symbol's own profile."""
    profile = get_crypto_profile(symbol)
    if timeframe not in CRYPTO_TIMEFRAMES:
        raise ValueError("unsupported crypto timeframe")
    minimum_history = max(
        profile.trend_slow_ema + 2,
        profile.volume_baseline_period + 1,
        profile.momentum_rsi_period + 2,
        profile.volatility_atr_period + 2,
    )
    if isinstance(train_size, bool) or not isinstance(train_size, int):
        raise ValueError("train_size must be an integer")
    if train_size < minimum_history:
        raise ValueError(
            f"train_size must be at least {minimum_history} for {profile.symbol}"
        )

    def signal(history: Sequence[Mapping[str, Any]]) -> int:
        report = analyze_crypto_symbol(profile.symbol, history, timeframe=timeframe)
        return 1 if report["decision"] == "BUY" else -1 if report["decision"] == "SELL" else 0

    result = run_walk_forward(
        candles,
        signal,
        train_size=train_size,
        test_size=test_size,
        step_size=step_size,
        initial_cash=initial_cash,
        fee_rate=fee_rate,
        slippage_rate=slippage_rate,
    )
    return {
        **result,
        "symbol": profile.symbol,
        "market_family": profile.market_family,
        "timeframe": timeframe,
        "strategy_profile": {
            "fast_ema": profile.trend_fast_ema,
            "slow_ema": profile.trend_slow_ema,
            "rsi_period": profile.momentum_rsi_period,
            "atr_period": profile.volatility_atr_period,
            "volume_baseline_period": profile.volume_baseline_period,
            "stop_atr_multiple": profile.stop_atr_multiple,
        },
        "data_kind": "USER_SUPPLIED_HISTORICAL_CANDLES",
        "live_verified": False,
        "live_orders_enabled": False,
        "paper_orders_created": False,
        "strategy_validation_status": "RESEARCH_ONLY_NOT_PROFITABILITY_VERIFIED",
    }
