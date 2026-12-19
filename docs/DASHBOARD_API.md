# Dashboard API (paper-only)

## Purpose

This milestone exposes the existing research engine to a web dashboard through a
small Python standard-library WSGI API. It adds no runtime dependency and does
not connect a broker, market-data provider, database, or external service.

## Start locally

From the repository root, after installing the package:

```bash
python -m aashu_quantum.api.server
```

The server binds only to `127.0.0.1:8000`. Remote/LAN binding is intentionally
rejected. Stop it with Ctrl+C.

## Routes

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Service and paper-only status |
| GET | `/api/v1/markets` | Planned market categories and provider availability |
| POST | `/api/v1/research` | Validate supplied OHLCV candles and return research council report |
| GET | `/api/v1/paper/portfolio` | Read virtual cash, positions, fees, realized P&L and latest trades |
| POST | `/api/v1/paper/orders` | Run risk checks and record a simulated paper order |

### Research request

Send JSON with at least 55 ordered candles. Timestamps must be timezone-aware
ISO-8601 strings. Each candle requires timestamp, open, high, low and close;
volume is optional.

```json
{
  "source": "local-csv",
  "require_live_verified": false,
  "candles": [
    {
      "timestamp": "2026-01-01T00:00:00+00:00",
      "open": 100.0,
      "high": 101.0,
      "low": 99.0,
      "close": 100.5,
      "volume": 12
    }
  ]
}
```

The example shows the shape only; one candle is not enough to run the council.
Client-supplied candles are always marked `CLIENT_SUPPLIED_UNVERIFIED` and
`live_verified=false`. Setting `require_live_verified=true` therefore fails
closed and returns a blocked report until a trusted provider-verification
integration exists.

## Safety and limits

- Paper orders are simulated locally only; no live order or broker route exists.
- SQLite ledger defaults to `.aashu_quantum/paper_ledger.sqlite3`; set `AASHU_QUANTUM_DB` to choose another local path.
- Starting virtual cash defaults to ₹100,000. It is not real money and is not a deposit.
- Each order requires a unique `request_id`; duplicate IDs are rejected. SELL orders can only reduce an existing long position; shorting is disabled.
- BUY/SELL requests pass the existing per-trade and portfolio risk checks. The ledger uses user-entered reference-price fills and simulated fees.
- Displayed P&L is realized P&L after fees only. There is no live mark-to-market or unrealized P&L; equity and exposure are tracked at cost.
- No live market data is fetched; the client supplies the candles.
- JSON request body is limited to 1,000,000 bytes.
- API errors do not expose stack traces.
- Responses use `Cache-Control: no-store`.
- Loopback-only binding is the supported deployment mode. Do not expose this
  unauthenticated development API to the public internet.
- The research council is deterministic and heuristic; its output is not a
  validated profitable strategy or financial advice.

## Next integration

The web dashboard can call these versioned routes from the same device. The local dashboard includes a virtual portfolio, paper-order form and trade journal. Authentication and public deployment are not provided.


## Web dashboard

The responsive, dependency-free UI is in `web/` and is served by the same
loopback API process:

- `GET /dashboard` (or `/`) serves the dashboard.
- `GET /assets/dashboard.css` and `GET /assets/dashboard.js` serve fixed
  allowlisted assets.
- The UI checks health and market coverage, then lets a user upload a CSV and
  submit its candles to the research endpoint.
- The browser displays the returned report as text; it does not execute signals
  or place orders.
- CSV parsing supports simple comma-separated files with a header row. Quoted
  fields containing commas are not supported in this first UI version.
- Keep the service local. The UI does not add authentication or public hosting.
