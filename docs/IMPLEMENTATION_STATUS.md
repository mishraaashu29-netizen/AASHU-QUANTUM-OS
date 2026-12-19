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
| Walk-forward backtesting | IMPLEMENTED | Sequential train/test folds, causal next-bar execution and fee/slippage assumptions |
| Portfolio risk assessment | TESTED | Gross exposure, concentration and aggregate stop-distance risk |
| Android app shell | TESTED IN CI | Simplified three-tab Compose app; Android unit tests and debug APK build passed on PR #33 head (run 50504162683) |
| Android local network policy | TESTED IN CI | Cleartext denied by default; localhost exception; Android CI run 50477864131 passed |
| Live trading | DISABLED | No broker integration or real-money order endpoint |

## Android capabilities

- Hindi-first native Kotlin + Jetpack Compose dashboard.
- Paper Account distinguishes not-yet-loaded positions, a failed account fetch and a successfully loaded empty account; each open position shows symbol, quantity and average cost beside its user-entered valuation price. Non-finite and non-positive marks are rejected by the UI.
- API health, market coverage, virtual portfolio, persistent kill switch and paper-trade CSV history.
- Risk-budget position sizing and portfolio-level risk assessment.
- OHLC research, SMC chart, indicator overlays, timeframe aggregation, candle-window selection, drag-to-pan and pinch-to-zoom.
- Walk-forward EMA crossover validation panel using user-supplied OHLC data; fold-level return and drawdown summary.
- Multi-timeframe council UI accepts 2–6 independently supplied timeframe candle arrays and reports alignment, per-timeframe decision and candle count.
- Walk-forward backtest panel uses the supplied OHLC candles, configurable training/test window sizes and fast/slow EMA periods.
- Android app uses `http://localhost:8000`; the Python API is loopback-only. Android does not start Termux or the Python API.

## Research and risk behavior

- Research agents are deterministic heuristics, not a connected LLM or validated profitable strategy.
- Multi-timeframe output is ALIGNED only when every supplied timeframe independently agrees on BUY or SELL. Conflicts, partial agreement and no direction fail closed to WAIT.
- Walk-forward backtesting reports sequential out-of-sample folds, average/median return, positive/negative/flat fold counts and worst fold drawdown. Each fold resets to the same virtual cash; no strategy profitability or future performance is implied.
- The caller must ensure timeframe datasets refer to the same instrument and suitable periods; their timestamps and cadence are not automatically synchronized.
- Walk-forward backtesting evaluates sequential out-of-sample windows. Signals see only prior bars and execute at the next bar open with configured fees and adverse slippage. Each fold resets to the same initial cash; overlapping test windows are possible when step size is smaller than test size.
- The built-in EMA crossover is a basic historical benchmark, not a validated trading edge. Results are not predictions; no parameter optimization or profit guarantee is implied.
- Portfolio risk inputs and mark prices are user-supplied and unverified. Short positions, fees, spread, slippage, gaps and stop execution uncertainty are not modeled in portfolio risk assessment.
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
- PR #21 Python CI passed: runs 50479130595 and 50479137331; Android CI was pending when the walk-forward branch was started.
- PR #33 Python CI passed on Python 3.11, 3.12 and 3.13: run 50504162677.
- PR #33 Android CI passed: run 50504162683; Android unit tests, debug APK build and artifact upload completed successfully. Artifact 17316112597 (9,112,876 bytes; expires 2027-01-02).

## Release rule

A feature is not TESTED until repeatable tests pass against committed source. A feature is not VERIFIED until end-to-end behavior is checked with reproducible evidence. Never describe a debug build as production-ready.


### Walk-forward benchmark extension
- Walk-forward folds now include a fee- and slippage-aware long-only buy-and-hold baseline, plus strategy excess return per fold and average excess return.
- The benchmark buys at the first out-of-sample bar open and marks at the final test-bar close; each fold is independently reset to the same virtual cash.
- This is a simple directional baseline, not a risk-matched benchmark. Dividends, funding, borrow costs and portfolio constraints are not modeled.
- No live data, broker connection or order creation is involved.

- Walk-forward benchmark reporting now includes per-fold buy-and-hold maximum drawdown and the worst benchmark drawdown across folds, calculated from each out-of-sample close-to-close mark path.
- Benchmark-relative drawdown reporting includes each fold's drawdown advantage (buy-and-hold drawdown minus strategy drawdown), average advantage across folds, and the number of folds where strategy drawdown is lower. Positive advantage means lower measured drawdown for the strategy; this is descriptive, not a risk-adjusted performance claim.

- Android walk-forward report now displays strategy versus buy-and-hold return, excess return, benchmark-beating fold count, and strategy/benchmark drawdown figures per summary and fold.

 
- Benchmark-relative return consistency now reports median and worst fold excess return, plus positive/negative/flat excess-fold counts and the positive-excess fold ratio. These are descriptive historical summaries, not statistical significance or evidence of a durable edge.

 
- Benchmark-relative excess reporting now includes population standard deviation across fold excess returns and the longest consecutive sequence of folds with negative excess return. The dispersion is descriptive (not an inferential confidence interval); streaks depend on fold ordering and overlapping windows.

- Android walk-forward report displays median/worst excess return, excess-return standard deviation, positive/negative/flat benchmark-relative fold counts and longest consecutive underperformance streak. Values are historical descriptors only.

 
- Walk-forward benchmark-relative reporting now includes downside excess deviation against a zero-excess target, plus average positive and average negative excess return conditional on their respective fold groups. These are descriptive fold statistics, not risk-adjusted ratios, confidence intervals or predictive claims.

- Android walk-forward reporting now displays downside excess deviation and conditional average positive/negative excess returns. These metrics summarize supplied historical folds and are not predictive or risk-adjusted performance guarantees.

- Android Paper Account now treats an API/JSON load failure as an error state, not an empty portfolio; valuation remains unavailable until a successful refresh.
