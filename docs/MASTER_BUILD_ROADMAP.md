# AASHU QUANTUM INFINITY — Master Build Roadmap

This document is the release checklist for the Android-first trading research OS. It is deliberately explicit: a feature is not complete merely because a screen, stub, or interface exists.

## Product contract

- Android-first, Hindi/Hinglish, minimal home screen with one primary ON/OFF control.
- Research and autonomous paper trading are the default operating modes.
- Live orders remain disabled unless a separately reviewed future release adds broker integration, explicit owner consent, authentication, and hard risk limits.
- No fabricated live prices, signals, feed status, backtest results, or AI capabilities.
- Every signal and simulated order must be traceable to timestamped market data, strategy version, configuration, and risk decision.

## Target user experience

### Home
- Large ON/OFF control for the research engine.
- Clear state: OFF, STARTING, SCANNING, WAITING_FOR_DATA, PAUSED_BY_RISK, ERROR.
- Market and instrument selector, timeframe selector, connection/freshness indicator.
- Live chart only when a verified feed is connected; otherwise show a clear no-feed state and last-known data label.
- One compact current analysis card: WAIT / setup candidate / rejected, with reasons.

### Research
- Candlestick chart and timeframe controls.
- EMA 20/50, RSI, ATR, VWAP, volume, Supertrend and configurable indicators.
- Market structure: swing points, BOS, CHOCH, FVG, liquidity sweep and order-block candidates.
- Multi-timeframe alignment, trend/volatility context, support/resistance.
- Explainable setup: entry zone, invalidation, stop, targets, RR, expiry and reasons.
- No BUY/SELL instruction if data is stale, incomplete, contradictory or not verified.

### Paper account
- Virtual balance, open positions, realized/unrealized P&L and trade history.
- Simulated order lifecycle: submitted, accepted/rejected, partially filled, filled, cancelled, closed.
- Fees, spread, slippage and conservative fill assumptions.
- Position sizing and portfolio exposure.
- Daily loss limit, max drawdown, max positions, cooldown and global kill switch.
- Clear distinction between open and closed P&L.

### Automation and monitoring
- Optional foreground trading-app reminder, only after Android user enables Accessibility permission.
- This reminder observes only the selected app's package transition. It does not read chart contents, capture screenshots, click, or place trades.
- Future chart capture requires a separate user-started Android MediaProjection consent flow and visible foreground service.
- Engine heartbeat, feed heartbeat, stale-feed rejection, reconnect/backoff and error reporting.
- Audit log for settings, signals, risk decisions, paper orders and shutdowns.

## Market coverage

The target catalogue includes:
- India: NIFTY, BANK NIFTY, equities and supported derivatives.
- Global: crypto, FX and gold/commodities.

Coverage is provider-specific, not automatic. Each instrument must declare exchange/venue, symbol mapping, timezone, trading calendar, supported intervals, source, licensing/terms, and whether data is delayed or real-time. Do not mark a market LIVE until a real adapter is implemented, credentials/entitlements are configured where required, timestamps and heartbeat are validated, and integration tests pass.

## Build modules and acceptance checklist

| Module | Required capabilities | Acceptance evidence |
|---|---|---|
| Market data | Provider adapters, normalized OHLCV, symbol catalogue, timestamps, reconnect | Provider integration tests and verified feed heartbeat |
| Data quality | Gap/duplicate/out-of-order detection, impossible-price checks, freshness and provenance | Bad/stale data rejected by tests |
| Chart | Candles, volume, zoom/scroll, timeframe aggregation, overlays | Known candle fixtures render correctly |
| Indicators | EMA, SMA, RSI, ATR, VWAP, Supertrend, volume metrics | Hand-checked unit tests; causal calculations |
| SMC | Swings, BOS, CHOCH, FVG, liquidity sweeps, OB candidates | No-lookahead fixtures and explicit invalidation |
| Multi-timeframe | Completed-bar alignment and confluence | Higher timeframe never leaks unfinished bars |
| Strategy engine | Versioned rules, setup scoring, entry/stop/target/invalidation | Reproducible signals and explainable evidence |
| Agent council | Trend, SMC, quant, volatility, risk critic; disagreement | Structured output; unavailable AI provider fallback |
| Risk engine | Sizing, daily loss, drawdown, exposure, cooldown, circuit breaker | Safety tests prove blocked orders cannot pass |
| Paper broker | Order state, fills, partial fills, fees, spread, slippage | Deterministic simulation and ledger reconciliation |
| Backtesting | Event-driven, fees/slippage, baselines, walk-forward, Monte Carlo | Chronological splits, no leakage, reproducible reports |
| Portfolio | Positions, P&L, exposure, trade journal | Correct accounting and missing-mark fail-closed behavior |
| Android UX | One-button home, chart, Hindi report, accessible controls | Android build and physical-device usability test |
| Automation | Opt-in app reminder, consent-based screen sharing only | Permission and privacy tests |
| Security | Secret storage, local API boundary, auth before remote exposure | Secret scan, threat review, no secrets in repo |
| Observability | Health, feed age, logs, audit, crash/error state | Simulated outage/recovery tests |
| Release | CI, signed build process, versioning, rollback | Green CI and reproducible release artifact |

## Release gates

### Gate A — Reliable core
- All existing Python and Android tests pass.
- Current data-quality and risk checks are reviewed.
- No feature reports success after an API failure.

### Gate B — One-button research UX
- ON starts only configured safe research jobs.
- OFF stops new scans and cancels scheduled work cleanly.
- UI never calls unverified data "live".
- Physical Android device test completed.

### Gate C — Verified market data
- One provider and one market segment at a time.
- Terms/licensing, API limits, symbols, timestamps, reconnect and stale-data behavior documented.
- Live status is shown only after end-to-end validation.

### Gate D — Autonomous paper trading
- Risk gate is mandatory for every paper order.
- Kill switch is tested under normal and failure conditions.
- Fees, spread, slippage and fill assumptions are visible.
- Strategy passes out-of-sample and walk-forward review before being enabled.

### Gate E — Optional broker research (not enabled by this roadmap)
- Separate threat model, broker API review, explicit user opt-in, least-privilege credentials, order preview, hard limits and emergency controls.
- No automatic live execution by default.

## Current verified baseline (2026-12-19)

- Python research, indicators, SMC, deterministic agent council, multi-timeframe analysis, risk checks, paper ledger and walk-forward backtesting exist in the repository.
- The market catalogue currently reports provider integration pending and live data unavailable.
- Android supports manual candle JSON research, paper account and an optional foreground-app reminder.
- The reminder does not inspect chart contents or take screenshots.
- PR #35 and PR #36 are open/draft and unmerged. Their CI has passed for the reported jobs, but this is not a physical-device verification.
- No exchange/broker market feed is currently connected; no live broker order execution exists.
- Android does not currently start the local Python API automatically.

## Status vocabulary

- PLANNED — documented only.
- IMPLEMENTED — code exists.
- TESTED — automated tests pass for the stated scope.
- VERIFIED — end-to-end behavior confirmed with reproducible evidence.
- BLOCKED — external dependency, permission, licensing or environment prevents completion.

Never promote a feature's status without evidence.