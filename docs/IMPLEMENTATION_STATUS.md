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
| Multi-timeframe alignment | IMPLEMENTED | New API compares separately supplied 1m/5m/15m/1h/4h/1d candle sets; Python CI passed run 50475421215 |\n| Portfolio risk assessment | TESTED | API calculates gross exposure, position concentration and aggregate stop-distance risk from supplied marks; Python CI passed on PR #18 head |
| Android app shell | TESTED IN CI | Kotlin + Jetpack Compose source; Android unit-test and debug-APK workflows passed on PR #18 head |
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


## Portfolio risk intelligence

Branch: `feature/portfolio-risk-intelligence`

- Adds `POST /api/v1/risk/portfolio-assessment` for separately supplied open long positions, mark prices and optional stop prices.
- Reports gross exposure, per-position equity concentration, aggregate stop-distance risk and configurable limits.
- Flags gross exposure, single-position concentration and total stop-risk breaches.
- Missing stop prices produce an INCOMPLETE result and withhold the aggregate stop-risk total.
- Inputs are unverified and not synchronized to market data. The assessment does not modify the ledger or create orders.
- Fees, spread, slippage, gaps, short positions and stop execution uncertainty are not modeled.
\n## Android portfolio risk panel

Branch: `feature/android-portfolio-risk-panel`

- Adds a Hindi-first Android panel for equity and a JSON array of open long positions.
- Calls `POST /api/v1/risk/portfolio-assessment` and displays gross exposure, max position concentration, aggregate estimated stop-distance risk, limit breaches and missing stop symbols.
- Missing stop prices are reported as incomplete by the backend; the aggregate stop-risk total is withheld.
- Inputs remain user-supplied and unverified; the panel does not create or modify orders.
- PR #18 Python CI passed (run `50477265319`) and Android CI passed (run `50477265292`); its debug APK artifact is available until 2027-01-02.
- Physical Android device testing has not been performed.

## Known limitations

- No live market-data provider is connected.
- Research agents are deterministic heuristics, not a validated profitable strategy or connected LLM.
- Backtesting and paper fills are simulations with documented market-model limitations.
- Android does not start Termux or the Python API; the API must be started separately.
- No authentication or remote deployment is provided.
- No live trading or real-money order execution is available.
- Multi-timeframe alignment is an API capability only; the Android UI does not yet submit multiple independent timeframe datasets.\n- Android portfolio risk panel passed Android CI, but physical device behavior has not been tested.

## Release rule

A feature is not TESTED until repeatable tests pass against committed source. A feature is not VERIFIED until end-to-end behavior is checked with reproducible evidence. Do not describe a debug build as production-ready.

### Android local-network security hardening
- Android cleartext traffic is denied by default through `network_security_config.xml`.
- The only cleartext exception is the `localhost` domain used by the loopback-only Python API; the app client now uses `http://localhost:8000`.
- This is a local-device development connection, not a remote or production transport. Physical-device/Termux connectivity still requires device testing.
