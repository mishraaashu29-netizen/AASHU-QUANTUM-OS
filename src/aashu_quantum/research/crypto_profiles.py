"""Independent research configuration for BTC and ETH spot/perpetual markets.

These profiles define separate research hypotheses, not profitable strategies.
They do not emit orders and must be validated with instrument-specific data.
"""
from __future__ import annotations

from dataclasses import dataclass


# Research coverage requested for TRADER AASHU. Provider availability is a
# separate concern: an adapter must explicitly support or safely aggregate
# each interval before it can be marked available.
CRYPTO_TIMEFRAMES: tuple[str, ...] = (
    "1m", "2m", "3m", "4m", "5m",
    "15m", "30m", "1h", "2h", "3h", "4h",
)


@dataclass(frozen=True)
class CryptoResearchProfile:
    symbol: str
    market_family: str
    trend_fast_ema: int
    trend_slow_ema: int
    momentum_rsi_period: int
    volatility_atr_period: int
    volume_baseline_period: int
    stop_atr_multiple: float
    notes: str


# Deliberately separate parameter sets. These are starting hypotheses for
# walk-forward testing, not recommendations or validated trading signals.
CRYPTO_RESEARCH_PROFILES: dict[str, CryptoResearchProfile] = {
    "BTCUSD": CryptoResearchProfile(
        symbol="BTCUSD",
        market_family="BITCOIN",
        trend_fast_ema=21,
        trend_slow_ema=55,
        momentum_rsi_period=14,
        volatility_atr_period=14,
        volume_baseline_period=30,
        stop_atr_multiple=2.0,
        notes=(
            "Test trend continuation and volatility expansion separately; "
            "reject entries when data quality or timeframe alignment fails."
        ),
    ),
    "ETHUSD": CryptoResearchProfile(
        symbol="ETHUSD",
        market_family="ETHEREUM",
        trend_fast_ema=18,
        trend_slow_ema=48,
        momentum_rsi_period=14,
        volatility_atr_period=14,
        volume_baseline_period=24,
        stop_atr_multiple=2.2,
        notes=(
            "Test momentum continuation and relative volatility separately "
            "from BTC; do not inherit BTC signals or parameters."
        ),
    ),
}


def get_crypto_profile(symbol: str) -> CryptoResearchProfile:
    """Return an independent profile or fail closed for unknown instruments."""
    key = str(symbol).strip().upper()
    try:
        return CRYPTO_RESEARCH_PROFILES[key]
    except KeyError as exc:
        raise ValueError(f"Unsupported crypto research symbol: {key}") from exc
