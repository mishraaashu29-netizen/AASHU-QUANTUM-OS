"""Strict validation for canonical OHLCV candle records."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, Iterable, Mapping


REQUIRED = ("timestamp", "open", "high", "low", "close")


def validate_candles(candles: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Validate ordered OHLCV records; reject malformed data instead of repairing it.

    Timestamps must be ISO-8601 strings and strictly increasing. Prices must be
    finite and positive. Volume, when supplied, must be finite and non-negative.
    """
    if isinstance(candles, (str, bytes, Mapping)):
        raise ValueError("candles must be an iterable of candle objects")

    rows = list(candles)
    if not rows:
        raise ValueError("at least one candle is required")

    cleaned: list[dict[str, Any]] = []
    previous: datetime | None = None

    for index, row in enumerate(rows):
        if not isinstance(row, Mapping):
            raise ValueError(f"candle {index} must be an object")
        missing = [key for key in REQUIRED if key not in row]
        if missing:
            raise ValueError(f"candle {index} missing fields: {', '.join(missing)}")

        stamp = row["timestamp"]
        if not isinstance(stamp, str):
            raise ValueError(f"candle {index} timestamp must be an ISO-8601 string")
        try:
            parsed = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"candle {index} has an invalid timestamp") from exc
        if parsed.tzinfo is None:
            raise ValueError(f"candle {index} timestamp must include a timezone")
        if previous is not None and parsed <= previous:
            raise ValueError("candle timestamps must be strictly increasing")
        previous = parsed

        values: dict[str, float] = {}
        for key in ("open", "high", "low", "close"):
            value = row[key]
            if isinstance(value, bool):
                raise ValueError(f"candle {index} {key} must be numeric")
            try:
                number = float(value)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"candle {index} {key} must be numeric") from exc
            if not math.isfinite(number) or number <= 0:
                raise ValueError(f"candle {index} {key} must be finite and positive")
            values[key] = number

        if values["high"] < max(values["open"], values["close"], values["low"]):
            raise ValueError(f"candle {index} high is below another OHLC value")
        if values["low"] > min(values["open"], values["close"], values["high"]):
            raise ValueError(f"candle {index} low is above another OHLC value")

        result: dict[str, Any] = {"timestamp": stamp, **values}
        if "volume" in row:
            volume = row["volume"]
            if isinstance(volume, bool):
                raise ValueError(f"candle {index} volume must be numeric")
            try:
                volume_number = float(volume)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"candle {index} volume must be numeric") from exc
            if not math.isfinite(volume_number) or volume_number < 0:
                raise ValueError(f"candle {index} volume must be finite and non-negative")
            result["volume"] = volume_number
        cleaned.append(result)

    return {"valid": True, "count": len(cleaned), "candles": cleaned}
