"""Read-only public market-data adapter for Delta Exchange India."""
from __future__ import annotations

import json
import re
import time
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE_URL = "https://api.india.delta.exchange"
SYMBOL_RE = re.compile(r"^[A-Z0-9-]{2,40}$")
RESOLUTIONS = {"1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "1d", "1w", "2w"}
MAX_CANDLES = 500


class DeltaExchangeError(ValueError):
    """Safe, user-facing public API error."""


class DeltaExchangePublic:
    """Unauthenticated public endpoints only. No account or order methods exist."""

    def __init__(self, opener: Callable[..., Any] = urlopen):
        self._opener = opener

    @staticmethod
    def _symbol(value: Any) -> str:
        symbol = str(value or "").strip().upper()
        if not SYMBOL_RE.fullmatch(symbol):
            raise DeltaExchangeError("Invalid Delta Exchange product symbol")
        return symbol

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        query = "?" + urlencode(params) if params else ""
        request = Request(
            BASE_URL + path + query,
            headers={"Accept": "application/json", "User-Agent": "TRADER-AASHU/1.0"},
            method="GET",
        )
        try:
            with self._opener(request, timeout=12) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise DeltaExchangeError(f"Delta Exchange HTTP error ({exc.code})") from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise DeltaExchangeError("Delta Exchange is unreachable; try again later") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise DeltaExchangeError("Delta Exchange returned invalid JSON") from exc
        if not isinstance(payload, dict) or payload.get("success") is False:
            raise DeltaExchangeError("Delta Exchange returned an unsuccessful response")
        return payload

    def status(self) -> dict[str, Any]:
        return {
            "provider": "DELTA_EXCHANGE_INDIA",
            "base_url": BASE_URL,
            "connected": True,
            "auth_required": False,
            "mode": "PUBLIC_READ_ONLY_MARKET_DATA",
            "live_orders_enabled": False,
            "credentials_persisted": False,
        }

    def ticker(self, symbol: str = "BTCUSD") -> dict[str, Any]:
        symbol = self._symbol(symbol)
        payload = self._get(f"/v2/tickers/{symbol}")
        result = payload.get("result")
        if not isinstance(result, dict):
            raise DeltaExchangeError("Ticker data is missing from Delta Exchange response")
        price = result.get("close") or result.get("last_price") or result.get("mark_price")
        try:
            last = float(price)
        except (TypeError, ValueError) as exc:
            raise DeltaExchangeError("Ticker price is missing or invalid") from exc
        if last <= 0:
            raise DeltaExchangeError("Ticker price is invalid")
        return {
            "provider": "DELTA_EXCHANGE_INDIA",
            "symbol": symbol,
            "last_price": last,
            "mark_price": _number(result.get("mark_price")),
            "spot_price": _number(result.get("spot_price")),
            "high_24h": _number(result.get("high")),
            "low_24h": _number(result.get("low")),
            "volume_24h": _number(result.get("volume")),
            "open_interest": _number(result.get("oi")),
            "timestamp": result.get("timestamp") or result.get("updated_at"),
            "data_kind": "LIVE_PUBLIC_TICKER",
            "live_verified": True,
            "live_orders_enabled": False,
        }

    def candles(self, symbol: str = "BTCUSD", resolution: str = "5m",
                start: int | None = None, end: int | None = None,
                limit: int = 200) -> dict[str, Any]:
        symbol = self._symbol(symbol)
        if resolution not in RESOLUTIONS:
            raise DeltaExchangeError("Unsupported candle resolution")
        try:
            limit = int(limit)
        except (TypeError, ValueError) as exc:
            raise DeltaExchangeError("Candle limit must be an integer") from exc
        if not 1 <= limit <= MAX_CANDLES:
            raise DeltaExchangeError(f"Candle limit must be between 1 and {MAX_CANDLES}")
        end = int(end or time.time())
        start = int(start or (end - 60 * 60 * 24))
        if start <= 0 or end <= start or end - start > 60 * 60 * 24 * 90:
            raise DeltaExchangeError("Invalid candle time range (maximum 90 days)")
        payload = self._get("/v2/history/candles", {
            "resolution": resolution, "symbol": symbol,
            "start": start, "end": end,
        })
        rows = payload.get("result")
        if not isinstance(rows, list):
            raise DeltaExchangeError("Historical candle data is missing")
        candles = []
        for row in rows[-limit:]:
            if not isinstance(row, dict):
                continue
            try:
                candle = {
                    "timestamp": int(row.get("time") or row.get("timestamp")),
                    "open": float(row["open"]), "high": float(row["high"]),
                    "low": float(row["low"]), "close": float(row["close"]),
                    "volume": float(row.get("volume") or 0),
                }
            except (KeyError, TypeError, ValueError):
                continue
            if min(candle["open"], candle["high"], candle["low"], candle["close"]) <= 0:
                continue
            if candle["high"] < max(candle["open"], candle["close"], candle["low"]):
                continue
            if candle["low"] > min(candle["open"], candle["close"], candle["high"]):
                continue
            candles.append(candle)
        return {
            "provider": "DELTA_EXCHANGE_INDIA",
            "symbol": symbol,
            "timeframe": resolution,
            "candles": candles,
            "candle_count": len(candles),
            "data_kind": "LIVE_VERIFIED_HISTORICAL_CANDLES",
            "live_verified": bool(candles),
            "live_orders_enabled": False,
        }


def _number(value: Any) -> float | None:
    try:
        number = float(value)
        return number if number >= 0 else None
    except (TypeError, ValueError):
        return None


PUBLIC_DELTA = DeltaExchangePublic()
