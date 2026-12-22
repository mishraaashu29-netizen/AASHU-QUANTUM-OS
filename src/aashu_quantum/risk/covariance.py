"""Portfolio covariance and volatility estimates from aligned close prices."""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any


def assess_portfolio_covariance(
    prices: Mapping[str, Sequence[float]],
    weights: Mapping[str, float],
) -> dict[str, Any]:
    """Estimate sample covariance of simple returns and weighted portfolio volatility.

    Weights are signed market-value fractions of portfolio equity. Results use the
    sampling frequency of the supplied closes and are not annualized.
    """
    if not isinstance(prices, Mapping) or not isinstance(weights, Mapping):
        raise ValueError("prices and weights must be objects")
    if not 2 <= len(prices) <= 50 or set(prices) != set(weights):
        raise ValueError("prices and weights must contain the same 2 to 50 symbols")
    symbols = list(prices)
    clean_prices: dict[str, list[float]] = {}
    count: int | None = None
    for symbol in symbols:
        if not isinstance(symbol, str) or not symbol.strip() or len(symbol) > 40:
            raise ValueError("symbols must be non-empty strings up to 40 characters")
        values = prices[symbol]
        if not isinstance(values, Sequence) or isinstance(values, (str, bytes)) or not 3 <= len(values) <= 10001:
            raise ValueError(f"{symbol}: provide 3 to 10001 aligned close prices")
        if count is None:
            count = len(values)
        elif len(values) != count:
            raise ValueError("all close-price arrays must have equal aligned lengths")
        clean = []
        for value in values:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{symbol}: close prices must be finite and positive")
            clean.append(float(value))
        clean_prices[symbol] = clean
        weight = weights[symbol]
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(weight):
            raise ValueError(f"{symbol}: weight must be finite")
    returns = {
        symbol: [series[i] / series[i - 1] - 1.0 for i in range(1, len(series))]
        for symbol, series in clean_prices.items()
    }
    sample_count = len(next(iter(returns.values())))
    means = {symbol: math.fsum(values) / sample_count for symbol, values in returns.items()}
    centered = {symbol: [v - means[symbol] for v in values] for symbol, values in returns.items()}
    covariance: dict[str, dict[str, float]] = {}
    for a in symbols:
        covariance[a] = {}
        for b in symbols:
            covariance[a][b] = math.fsum(
                x * y for x, y in zip(centered[a], centered[b])
            ) / (sample_count - 1)
    clean_weights = {symbol: float(weights[symbol]) for symbol in symbols}
    marginal = {
        a: math.fsum(covariance[a][b] * clean_weights[b] for b in symbols)
        for a in symbols
    }
    variance = math.fsum(clean_weights[a] * marginal[a] for a in symbols)
    if variance < -1e-12:
        raise ValueError("covariance calculation produced invalid negative portfolio variance")
    variance = max(0.0, variance)
    volatility = math.sqrt(variance)
    correlations: dict[str, dict[str, float | None]] = {}
    for a in symbols:
        correlations[a] = {}
        for b in symbols:
            denom = math.sqrt(max(0.0, covariance[a][a] * covariance[b][b]))
            correlations[a][b] = max(-1.0, min(1.0, covariance[a][b] / denom)) if denom > 0 else None
    contributions = {
        symbol: clean_weights[symbol] * marginal[symbol]
        for symbol in symbols
    }
    return {
        "mode": "RESEARCH_ONLY",
        "status": "OK",
        "symbols": symbols,
        "aligned_close_count": count,
        "return_count": sample_count,
        "weights": clean_weights,
        "gross_weight_fraction": math.fsum(abs(v) for v in clean_weights.values()),
        "net_weight_fraction": math.fsum(clean_weights.values()),
        "covariance": covariance,
        "correlation": correlations,
        "portfolio_variance_per_period": variance,
        "portfolio_volatility_per_period": volatility,
        "variance_contribution_by_symbol": contributions,
        "data_kind": "CLIENT_SUPPLIED_ALIGNED_CLOSES",
        "live_verified": False,
        "live_orders_enabled": False,
        "warning": "Sample covariance uses supplied close-price frequency; volatility is not annualized and can change. This is not a trade or hedge signal.",
    }
