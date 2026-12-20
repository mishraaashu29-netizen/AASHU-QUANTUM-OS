"""Rolling cross-asset correlation analytics from aligned close prices."""
from __future__ import annotations
import math
from collections.abc import Mapping, Sequence
from typing import Any


def _rank(values: list[float]) -> list[float]:
    ordered = sorted(enumerate(values), key=lambda item: item[1])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(ordered):
        j = i + 1
        while j < len(ordered) and ordered[j][1] == ordered[i][1]:
            j += 1
        rank = (i + 1 + j) / 2.0
        for k in range(i, j):
            ranks[ordered[k][0]] = rank
        i = j
    return ranks


def _pearson(x: list[float], y: list[float]) -> float | None:
    if len(x) != len(y) or len(x) < 2:
        return None
    mx, my = sum(x) / len(x), sum(y) / len(y)
    dx, dy = [v - mx for v in x], [v - my for v in y]
    vx, vy = sum(v * v for v in dx), sum(v * v for v in dy)
    if vx <= 0 or vy <= 0:
        return None
    return max(-1.0, min(1.0, sum(a * b for a, b in zip(dx, dy)) / math.sqrt(vx * vy)))


def _matrix(returns: dict[str, list[float]], method: str) -> dict[str, dict[str, float | None]]:
    symbols = list(returns)
    values = {s: (_rank(returns[s]) if method == "spearman" else returns[s]) for s in symbols}
    return {a: {b: _pearson(values[a], values[b]) for b in symbols} for a in symbols}


def analyze_correlation(prices: Mapping[str, Sequence[float]], *,
                        windows: Sequence[int] = (7, 14, 30, 60, 90),
                        periods_per_day: int = 1) -> dict[str, Any]:
    """Compute rolling Pearson/Spearman matrices; series must be timestamp-aligned."""
    if not isinstance(prices, Mapping) or not 2 <= len(prices) <= 50:
        raise ValueError("prices must contain between 2 and 50 symbols")
    if isinstance(periods_per_day, bool) or not isinstance(periods_per_day, int) or periods_per_day < 1:
        raise ValueError("periods_per_day must be a positive integer")
    clean: dict[str, list[float]] = {}
    length = None
    for raw_symbol, raw_values in prices.items():
        if not isinstance(raw_symbol, str) or not raw_symbol.strip() or len(raw_symbol) > 40:
            raise ValueError("symbol must be a non-empty string up to 40 characters")
        symbol = raw_symbol.strip().upper()
        if symbol in clean:
            raise ValueError(f"duplicate symbol: {symbol}")
        if not isinstance(raw_values, Sequence) or isinstance(raw_values, (str, bytes)):
            raise ValueError(f"{symbol}: prices must be an array")
        if length is None:
            length = len(raw_values)
        elif len(raw_values) != length:
            raise ValueError("all price series must be aligned and have equal length")
        if len(raw_values) < 3:
            raise ValueError(f"{symbol}: at least 3 close prices are required")
        values = []
        for value in raw_values:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{symbol}: prices must be finite and positive")
            values.append(float(value))
        clean[symbol] = values
    days = sorted(set(windows))
    if not days or any(isinstance(w, bool) or not isinstance(w, int) or w < 2 or w > 365 for w in days):
        raise ValueError("windows must contain integers from 2 to 365")
    returns = {s: [v[i] / v[i - 1] - 1.0 for i in range(1, len(v))] for s, v in clean.items()}
    available = len(next(iter(returns.values())))
    output = {}
    for day_count in days:
        count = day_count * periods_per_day
        if available < count:
            output[str(day_count)] = {"status": "INSUFFICIENT_HISTORY", "required_returns": count,
                                      "available_returns": available, "pearson": None, "spearman": None}
            continue
        sample = {s: vals[-count:] for s, vals in returns.items()}
        pearson, spearman = _matrix(sample, "pearson"), _matrix(sample, "spearman")
        symbols = list(sample)
        pair_values = [pearson[a][b] for i, a in enumerate(symbols) for b in symbols[i + 1:]]
        valid = [v for v in pair_values if v is not None]
        average = sum(valid) / len(valid) if valid else None
        regime = "UNKNOWN" if average is None else ("HIGH" if average >= .75 else "MEDIUM" if average >= .40 else "LOW")
        output[str(day_count)] = {"status": "OK", "sample_returns": count, "pearson": pearson,
                                  "spearman": spearman, "average_pairwise_pearson": average, "regime": regime}
    return {"mode": "RESEARCH_ONLY", "method": ["pearson", "spearman"],
            "periods_per_day": periods_per_day, "symbols": list(clean), "return_count": available,
            "windows": output, "data_kind": "CLIENT_SUPPLIED_ALIGNED_CLOSES",
            "live_verified": False, "live_orders_enabled": False,
            "warning": "Correlation is historical and can change rapidly; it is not a hedge or a trade signal."}
