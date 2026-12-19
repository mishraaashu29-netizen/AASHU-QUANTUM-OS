# Market Data Engine

## Implemented foundation
- Canonical OHLCV validation and provider-record normalization.
- Local CSV import using timestamp, open, high, low, close and optional volume columns.
- Explicit source provenance and freshness classification.
- A provider-unavailable response that returns no fabricated candles.
- Planned market categories: equities, indices, forex, crypto and commodities.

## Important status distinction
`FRESH_UNVERIFIED` means the last timestamp is within the configured age threshold. It does **not** prove that a provider is connected or that the data is real-time. `live_verified` remains false until a real provider adapter, authentication, timestamp/heartbeat checks and operational tests are implemented.

## Provider integrations pending
No exchange, broker or market-data provider is connected by this milestone. API keys, licensing, free-tier quotas, exchange permissions and symbol mappings must be reviewed before adding a provider. Do not treat demo candles or local CSV files as live market data.

## CSV format
Required header: `timestamp,open,high,low,close`. Optional: `volume`. Timestamps must be timezone-aware ISO-8601 and strictly increasing. Invalid records fail closed; the loader does not silently repair missing or malformed prices.
