"""Automatic independent BTC/ETH multi-timeframe market research.

Fetches public candles only. It never creates or submits orders.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from aashu_quantum.data.delta_exchange import DeltaExchangePublic, DeltaExchangeError
from aashu_quantum.data.resample import aggregate_candles
from aashu_quantum.research.crypto_profiles import CRYPTO_TIMEFRAMES
from aashu_quantum.research.crypto_strategy import analyze_crypto_symbol

# Use the smallest supported source cadence that divides the target interval.
# 3h is safely aggregated from 1h; 2m and 4m from 1m.
SOURCE_BY_TARGET = {
    "1m": ("1m", None), "2m": ("1m", 120),
    "3m": ("3m", None), "4m": ("1m", 240),
    "5m": ("5m", None), "15m": ("15m", None),
    "30m": ("30m", None), "1h": ("1h", None),
    "2h": ("2h", None), "3h": ("1h", 10800),
    "4h": ("4h", None),
}


def run_crypto_multi_timeframe_research(
    symbol: str,
    *,
    provider: DeltaExchangePublic | None = None,
    limit: int = 500,
) -> dict[str, Any]:
    """Fetch and analyze every requested interval, reporting unavailable honestly."""
    client = provider or DeltaExchangePublic()
    normalized = str(symbol).strip().upper()
    reports: dict[str, Any] = {}
    for target in CRYPTO_TIMEFRAMES:
        source, aggregate_seconds = SOURCE_BY_TARGET[target]
        try:
            market = client.candles(normalized, resolution=source, limit=limit)
            candles = market["candles"]
            if aggregate_seconds is not None:
                # Delta returns Unix-second timestamps; the shared aggregator
                # deliberately accepts canonical timezone-aware ISO-8601 only.
                canonical = [
                    {
                        **row,
                        "timestamp": datetime.fromtimestamp(
                            int(row["timestamp"]), tz=timezone.utc
                        ).isoformat().replace("+00:00", "Z"),
                    }
                    for row in candles
                ]
                aggregated = aggregate_candles(canonical, aggregate_seconds)
                candles = aggregated["candles"]
                aggregation = {
                    "method": "STRICT_OHLCV_AGGREGATION",
                    "source_timeframe": source,
                    "dropped_incomplete_buckets": aggregated["dropped_incomplete_buckets"],
                }
            else:
                aggregation = {"method": "PROVIDER_NATIVE", "source_timeframe": source}
            report = analyze_crypto_symbol(normalized, candles, timeframe=target)
            report["market_data"] = {
                "provider": market["provider"],
                "data_kind": market["data_kind"],
                "source_live_verified": bool(market["live_verified"]),
                "aggregation": aggregation,
            }
            if not market["live_verified"]:
                report["decision"] = "WAIT"
                report["reason"] = "Provider did not verify market data; no setup is allowed."
            reports[target] = report
        except (DeltaExchangeError, ValueError, KeyError, TypeError) as exc:
            reports[target] = {
                "symbol": normalized, "timeframe": target, "decision": "WAIT",
                "data_quality": "UNAVAILABLE", "live_verified": False,
                "paper_order_created": False, "reason": str(exc),
                "source_timeframe": source,
            }

    available = sum(item.get("data_quality") != "UNAVAILABLE" for item in reports.values())
    return {
        "symbol": normalized,
        "provider": "DELTA_EXCHANGE_INDIA",
        "research_mode": "PUBLIC_DATA_READ_ONLY",
        "timeframes_requested": list(CRYPTO_TIMEFRAMES),
        "timeframes_returned": len(reports),
        "timeframes_with_valid_data": available,
        "decision": "WAIT",
        "live_orders_enabled": False,
        "paper_order_created": False,
        "reports": reports,
    }
