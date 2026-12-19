# Implementation Status

Last reviewed: 2026-12-19

## Verified milestones

| Area | Status | Evidence |
|---|---|---|
| Python research engine | TESTED | Existing CI passed on Python 3.11, 3.12 and 3.13; latest branch CI is required for new changes |
| Web dashboard and local API | IMPLEMENTED | Standard-library WSGI API and static dashboard on feature branches |
| Persistent paper ledger | IMPLEMENTED | SQLite paper-only ledger, trade journal, kill switch and CSV export |
| Portfolio valuation | TESTED | User-supplied unverified marks; partial marks withhold total equity/P&L |
| Risk-budget position sizing | IMPLEMENTED | Paper-only calculator, API and Android input panel |
| Multi-timeframe alignment | IMPLEMENTED | New API compares separately supplied 1m/5m/15m/1h/4h/1d candle sets; latest CI pending |
| Android app shell | IMPLEMENTED | Kotlin + Jetpack Compose source under app/ |
| Android build pipeline | IMPLEMENTED | GitHub Actions runs unit tests and assembles a debug APK |
| Live trading | DISABLED | No broker integration or real-money order endpoint |

## Android app foundation

Branch: `feature/android-app-foundation`

Implemented:
- Native Kotlin + Jetpack Compose Android project structure.
- Strict OHLCV timeframe aggregation API for 1m, 5m, 15m, 1h, 4h and 1d outputs when supplied source cadence divides the requested interval.
- Android timeframe controls aggregate supplied candles before running research.
- Aggregation requires constant source cadence and UTC-aligned complete buckets; incomplete leading/trailing buckets are omitted and reported. Aggregated data remains unverified.
- Hindi-first mobile dashboard with system safety status.
- Read-only local API health and paper portfolio calls.
- Explicit disconnected state when the local API is unavailable.
- Android GitHub Actions workflow runs unit tests and builds a debug APK artifact.
- Chart supports selectable candle windows, drag-to-pan and pinch-to-zoom in source; the newest revision must pass Android CI and device testing.

## Risk-budget sizing

Branch: `feature/risk-based-position-sizing`

- Adds `POST /api/v1/risk/position-size` with risk-budget and notional caps, stop-side validation and quantity-step rounding.
- Android panel accepts equity, entry, stop, risk percent, notional cap and quantity step.
- Inputs are user supplied and unverified; this endpoint only calculates a suggested paper quantity and never creates an order.
- Fees, spread, slippage, gaps and stop execution uncertainty are not modeled.

## Multi-timeframe alignment

Branch: `feature/multi-timeframe-alignment`

- Adds `POST /api/v1/research/multi-timeframe`; request body contains a `frames` object with two to six separately supplied timeframe candle arrays.
- Each timeframe is independently evaluated by the deterministic research council and reports its own decision, latest price, agent assessments and last candle timestamp.
- Output is ALIGNED only when every supplied timeframe has the same directional decision; conflicts and WAIT signals fail closed to WAIT.
- Timeframe arrays are not generated or synchronized automatically. Their timestamps, instrument identity and candle cadence remain the caller's responsibility.
- Data is explicitly marked USER_SUPPLIED_UNVERIFIED_CANDLES; no live data is claimed and no orders are created.

## Known limitations

- No live market-data provider is connected.
- Research agents are deterministic heuristics, not a validated profitable strategy or connected LLM.
- Backtesting and paper fills are simulations with documented market-model limitations.
- Android does not start Termux or the Python API; the API must be started separately.
- No authentication or remote deployment is provided.
- No live trading or real-money order execution is available.
- Multi-timeframe alignment is an API capability only; the Android UI does not yet submit multiple independent timeframe datasets.

## Release rule

A feature is not TESTED until repeatable tests pass against committed source. A feature is not VERIFIED until end-to-end behavior is checked with reproducible evidence. Do not describe a debug build as production-ready.
