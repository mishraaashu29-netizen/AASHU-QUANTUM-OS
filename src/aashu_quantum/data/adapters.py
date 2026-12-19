"""Provider-neutral market data adapters and explicit source status."""
from __future__ import annotations
import csv
from datetime import datetime, timezone
from pathlib import Path
from collections.abc import Iterable, Mapping
from typing import Any
from aashu_quantum.data.quality import validate_candles

CANONICAL_FIELDS = ("timestamp", "open", "high", "low", "close", "volume")


def normalize_records(records: Iterable[Mapping[str, Any]], *, source: str) -> dict[str, Any]:
    """Validate provider records and label their provenance; never imply they are live."""
    if not isinstance(source, str) or not source.strip():
        raise ValueError("source must be a non-empty name")
    checked = validate_candles(records)
    return {"status": "DATA_AVAILABLE", "source": source, "data_kind": "UNVERIFIED_PROVIDER_SNAPSHOT", "live_verified": False, "count": checked["count"], "candles": checked["candles"]}


def load_csv_candles(path: str | Path, *, source_name: str | None = None) -> dict[str, Any]:
    """Load canonical OHLCV CSV columns from a local file, with no network access."""
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"market data CSV not found: {file_path}")
    with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV must include a header row")
        missing = [name for name in ("timestamp", "open", "high", "low", "close") if name not in reader.fieldnames]
        if missing:
            raise ValueError("CSV missing required columns: " + ", ".join(missing))
        records = []
        for row in reader:
            records.append({key: row[key] for key in CANONICAL_FIELDS if key in row and row[key] != ""})
    return normalize_records(records, source=source_name or f"CSV:{file_path.name}")


def source_status(*, source: str, data_kind: str, last_timestamp: str | None, max_age_seconds: float, now: datetime | None = None) -> dict[str, Any]:
    """Classify freshness only; freshness alone never proves a feed is live."""
    if not isinstance(max_age_seconds, (int, float)) or isinstance(max_age_seconds, bool) or not __import__("math").isfinite(max_age_seconds) or max_age_seconds < 0:
        raise ValueError("max_age_seconds must be non-negative")
    if last_timestamp is None:
        return {"source": source, "status": "NO_DATA", "data_kind": data_kind, "live_verified": False, "age_seconds": None}
    try:
        stamp = datetime.fromisoformat(last_timestamp.replace("Z", "+00:00"))
    except (AttributeError, ValueError) as exc:
        raise ValueError("last_timestamp must be ISO-8601") from exc
    if stamp.tzinfo is None:
        raise ValueError("last_timestamp must include a timezone")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("now must include a timezone")
    age = (current - stamp).total_seconds()
    if age < 0:
        return {"source": source, "status": "FUTURE_TIMESTAMP", "data_kind": data_kind, "live_verified": False, "age_seconds": age}
    status = "FRESH_UNVERIFIED" if age <= max_age_seconds else "STALE"
    return {"source": source, "status": status, "data_kind": data_kind, "live_verified": False, "age_seconds": age}


def unavailable_provider_status(provider: str, reason: str = "No provider credentials or adapter configured") -> dict[str, Any]:
    """Explicitly report that a provider is not connected; never fabricate candles."""
    return {"provider": provider, "status": "NOT_CONFIGURED", "live_verified": False, "candles": [], "reason": reason}
