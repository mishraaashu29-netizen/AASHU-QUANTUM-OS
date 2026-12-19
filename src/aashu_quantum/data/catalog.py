"""Market universe metadata and provider availability; no invented quotes."""
from __future__ import annotations

SUPPORTED_MARKET_TYPES = ("EQUITY", "INDEX", "FOREX", "CRYPTO", "COMMODITY")


def market_catalog() -> dict[str, object]:
    return {
        "markets": list(SUPPORTED_MARKET_TYPES),
        "coverage_status": "INTEGRATION_PENDING",
        "providers": [],
        "live_data_available": False,
        "note": "Market types are planned coverage categories, not connected data feeds.",
    }
