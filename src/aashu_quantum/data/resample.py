"""Strict OHLCV timeframe aggregation for regularly sampled candles."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

from aashu_quantum.data.quality import validate_candles


SUPPORTED_INTERVALS = (60, 120, 180, 240, 300, 900, 1800, 3600, 7200, 10800, 14400, 86400)


def aggregate_candles(
    candles: list[Mapping[str, Any]], interval_seconds: int
) -> dict[str, Any]:
    """Aggregate complete, aligned buckets; reject irregular or ambiguous input.

    Input timestamps denote candle opening times. Source cadence is inferred
    from the first two timestamps and must remain constant. Incomplete leading
    and trailing buckets are omitted, never padded or represented as complete.
    """
    if isinstance(interval_seconds, bool) or not isinstance(interval_seconds, int):
        raise ValueError("interval_seconds must be an integer")
    if interval_seconds not in SUPPORTED_INTERVALS:
        raise ValueError("unsupported interval_seconds")
    checked = validate_candles(candles)["candles"]
    if len(checked) < 2:
        raise ValueError("at least two candles are required to infer source cadence")

    stamps = [
        datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")).astimezone(timezone.utc)
        for row in checked
    ]
    epochs = [int(stamp.timestamp()) for stamp in stamps]
    deltas = [right - left for left, right in zip(epochs, epochs[1:])]
    cadence = deltas[0]
    if cadence <= 0 or any(delta != cadence for delta in deltas):
        raise ValueError("source candle timestamps must have a constant cadence")
    if interval_seconds % cadence != 0:
        raise ValueError("source cadence must divide the requested interval")
    volume_presence = ["volume" in row for row in checked]
    if any(volume_presence) and not all(volume_presence):
        raise ValueError("volume must be present on every candle or omitted from every candle")

    expected = interval_seconds // cadence
    buckets: dict[int, list[dict[str, Any]]] = {}
    for epoch, row in zip(epochs, checked):
        bucket_start = (epoch // interval_seconds) * interval_seconds
        buckets.setdefault(bucket_start, []).append(row)

    output: list[dict[str, Any]] = []
    dropped = 0
    for bucket_start in sorted(buckets):
        rows = buckets[bucket_start]
        first_epoch = int(datetime.fromisoformat(rows[0]["timestamp"].replace("Z", "+00:00")).timestamp())
        aligned = first_epoch == bucket_start
        complete = aligned and len(rows) == expected
        if complete:
            complete = all(
                int(datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")).timestamp())
                == bucket_start + index * cadence
                for index, row in enumerate(rows)
            )
        if not complete:
            dropped += 1
            continue

        stamp = datetime.fromtimestamp(bucket_start, tz=timezone.utc).isoformat().replace("+00:00", "Z")
        result: dict[str, Any] = {
            "timestamp": stamp,
            "open": rows[0]["open"],
            "high": max(row["high"] for row in rows),
            "low": min(row["low"] for row in rows),
            "close": rows[-1]["close"],
        }
        if all("volume" in row for row in rows):
            result["volume"] = sum(row["volume"] for row in rows)
        output.append(result)

    return {
        "status": "AGGREGATED_UNVERIFIED",
        "live_verified": False,
        "interval_seconds": interval_seconds,
        "source_cadence_seconds": cadence,
        "input_count": len(checked),
        "output_count": len(output),
        "dropped_incomplete_buckets": dropped,
        "candles": output,
    }
