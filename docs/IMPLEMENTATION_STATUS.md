# Implementation Status

Last reviewed: 2026-12-19

## Verified milestones

| Area | Status | Evidence |
|---|---|---|
| Python research engine and tests | TESTED | GitHub Actions run 50462216192 passed on Python 3.11, 3.12 and 3.13 for portfolio valuation code |
| Web dashboard and local API | IMPLEMENTED | Standard-library WSGI API and static dashboard on feature branches |
| Persistent paper ledger | IMPLEMENTED | SQLite paper-only ledger, trade journal, kill switch and CSV export |
| Portfolio valuation | TESTED | User-supplied unverified marks; partial marks withhold total equity/P&L |
| Android app shell | IMPLEMENTED | Kotlin + Jetpack Compose source under app/ |
| Android build pipeline | IMPLEMENTED | .github/workflows/android.yml; first CI run pending |
| Live trading | DISABLED | No broker integration or real-money order endpoint |

## Android app foundation

Branch: `feature/android-app-foundation`

Implemented:
- Native Kotlin + Jetpack Compose Android project structure.
- Strict OHLCV timeframe aggregation API for 1m, 5m, 15m, 1h, 4h and 1d outputs when the supplied source cadence divides the requested interval; inconsistent volume fields are rejected and timezone offsets normalized to UTC.
- Android timeframe controls for 1m, 5m, 15m, 1h, 4h and 1d that aggregate supplied candles before running research.
- Aggregation requires constant source cadence and UTC-aligned complete buckets; incomplete leading/trailing buckets are omitted and reported. All aggregated data remains unverified.
- Hindi-first mobile dashboard with system safety status.
- Read-only local API health and paper portfolio calls.
- Explicit disconnected state when the local API is unavailable.
- Android GitHub Actions workflow to run unit tests and build a debug APK artifact.
- A unit test asserting the Android runtime remains PAPER_ONLY.

Not yet verified:
- Latest pinch-to-zoom Android Gradle CI run.
- APK installation and runtime behavior on a physical Android device.
- Latest native timeframe-selection and aggregation UI build, plus end-to-end device validation.

## Known limitations

- No live market-data provider is connected.
- Research agents are deterministic heuristics, not a validated profitable strategy.
- Backtesting and paper fills are simulations with documented market-model limitations.
- Android does not start Termux or the Python API; the API must be started separately.
- No authentication or remote deployment is provided.
- No live trading or real-money order execution is available.

## Release rule

A feature is not TESTED until repeatable tests pass against committed source. A feature is not VERIFIED until end-to-end behavior is checked with reproducible evidence. Do not describe a debug build as production-ready.
