# Implementation Status

Last reviewed: 2026-12-19

## Verified milestones

| Area | Status | Evidence |
|---|---|---|
| Python research engine | TESTED | Python 3.11, 3.12 and 3.13 CI on feature branches |
| Web dashboard and local API | IMPLEMENTED | Standard-library WSGI API; loopback binding only |
| Persistent paper ledger | IMPLEMENTED | SQLite virtual cash, paper trade journal, kill switch and CSV export |
| Portfolio valuation | TESTED | User-supplied marks; incomplete marks withhold total equity/P&L |
| Risk-budget position sizing | IMPLEMENTED | Risk-budget and notional caps; paper estimate only |
| Multi-timeframe alignment | IMPLEMENTED | Deterministic council compares 2–6 separately supplied candle sets |
| Portfolio risk assessment | TESTED | Gross exposure, concentration and aggregate stop-distance risk |
| Android app shell | TESTED IN CI | Jetpack Compose debug build and unit tests passed on PR #20 head |
| Android local network policy | TESTED IN CI | Cleartext denied by default; localhost exception; Android CI run 50477864131 passed |
| Live trading | DISABLED | No broker integration or real-money order endpoint |

## Android capabilities

- Hindi-first native Kotlin + Jetpack Compose dashboard.
- API health, market coverage, virtual portfolio, persistent kill switch and paper-trade CSV history.
- Risk-budget position sizing and portfolio-level risk assessment.
- OHLC research, SMC chart, indicator overlays, timeframe aggregation, candle-window selection, drag-to-pan and pinch-to-zoom.
- Multi-timeframe council UI accepts 2–6 independently supplied timeframe candle arrays and reports alignment, per-timeframe decision and candle count.
- Android app uses `http://localhost:8000`; the Python API is loopback-only. Android does not start Termux or the Python API.

## Research and risk behavior

- Research agents are deterministic heuristics, not a connected LLM or validated profitable strategy.
- Multi-timeframe output is ALIGNED only when every supplied timeframe independently agrees on BUY or SELL. Conflicts, partial agreement and no direction fail closed to WAIT.
- The caller must ensure timeframe datasets refer to the same instrument and suitable periods; their timestamps and cadence are not automatically synchronized.
- Portfolio risk inputs and mark prices are user-supplied and unverified. Short positions, fees, spread, slippage, gaps and stop execution uncertainty are not modeled.
- Position sizing excludes fees, spread, slippage, gaps and stop execution uncertainty.

## Security and release limitations

- Android cleartext traffic is denied by default; only `localhost` is allowed for local development API access.
- The Python API binds to loopback only and is not remotely deployed.
- No authentication or live market-data provider is connected.
- No live trading, broker integration or real-money order execution is available.
- Debug APK CI success is not a production release and does not prove physical-device/Termux connectivity.
- Physical Android device testing remains outstanding.

## CI evidence

- PR #19 Android CI passed: run 50477743768; debug artifact 17306051156.
- PR #20 Python CI passed: run 50477871032.
- PR #20 Android CI passed: run 50477864131; debug artifact 17305064961.

## Release rule

A feature is not TESTED until repeatable tests pass against committed source. A feature is not VERIFIED until end-to-end behavior is checked with reproducible evidence. Never describe a debug build as production-ready.
