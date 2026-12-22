# TRADER AASHU — Product Requirements and Delivery Gates

## Product promise

TRADER AASHU must be a usable Android trading application, not a chat-bot skin or a screen that only prints signals. The user-facing app should stay simple while market research, data checks, strategy evaluation, and portfolio monitoring run automatically in the background.

A feature is not described as complete until it is implemented, tested, and verified in the running app. A Git commit alone is not proof of working functionality.

## User experience

Only two primary destinations:
- **Home:** live/verified chart, selected market, research state, current positions, order controls, clear realized and unrealized P&L, and one prominent Auto ON/OFF control.
- **Account:** balances, paper funds, connected broker/exchange status, permissions, and account activity.

Avoid a bot-like chat interface, excessive tabs, manual timeframe switching, and repeated setup questions. Show concise explanations only when an action or risk needs the user's attention.

## Independent market research

### Crypto
BTC and ETH must have independent data validation, features, strategy parameters, backtests, paper portfolios, and performance reports. A signal from BTC must never be copied to ETH.

### India derivatives
Nifty and Bank Nifty must have independent instrument metadata, expiry handling, options-chain/OI/IV/Greeks data validation, strategies, risk limits, and paper portfolios. Crypto indicators must not be blindly reused for options.

## Automatic multi-timeframe analysis

Required research intervals: 1m, 2m, 3m, 4m, 5m, 15m, 30m, 1h, 2h, 3h, and 4h.

Use provider-native intervals where available. Otherwise aggregate only from validated lower-timeframe candles with correct timezone boundaries and complete OHLCV semantics. Never label an interval live or verified if it is synthetic, incomplete, stale, or unavailable. Missing data must produce an explicit unavailable state, not a guessed signal.

## Execution modes

1. **Research:** read-only market data and analysis.
2. **Paper:** simulated orders with fees, spread, slippage, risk checks, persistent ledger, and trade journal.
3. **Live:** a separate, disabled-by-default mode. It can only be enabled after an official broker/exchange API integration is implemented and tested, account ownership is connected through a secure authorization flow, permissions are least-privilege, and the user explicitly enables live execution. Never request or store API secrets in chat or source control. Never request withdrawal permissions.

Paper and live portfolios must be isolated. Paper results must never be represented as live performance. Auto mode must obey hard risk limits and a kill switch; AI research cannot override deterministic risk gates. Any live order must be auditable and require explicit user authorization according to the final execution policy.

## Required validation before release

- Unit and integration tests for data providers, timeframe aggregation, strategy signals, order sizing, fees, ledger accounting, and kill switch.
- Replay/backtest tests that prevent look-ahead and survivorship leakage where applicable.
- Walk-forward and out-of-sample evaluation; report drawdown, expectancy, win/loss distribution, fees, slippage, and sample size, not only win rate.
- Paper trading soak test across BTC and ETH independently, with reconnect, stale-data, duplicate-order, and restart recovery tests.
- Android build and installation verification on a supported device.
- End-to-end verification that the Home and Account screens, account state, positions, P&L, and controls work.
- Live trading remains unavailable until the above release gates and broker-specific compliance checks pass.

## Honest status vocabulary

- **PLANNED:** specified, not implemented.
- **IMPLEMENTED:** code exists, but may not be fully tested.
- **TESTED:** automated tests pass for the stated scope.
- **VERIFIED:** end-to-end behavior has been observed with reproducible evidence.
- **BLOCKED:** an external dependency or missing authorization prevents progress.

Do not tell the user to install or run anything until there is a complete candidate build and a concise, verified installation procedure. Do not claim autonomous real-money trading works before a broker integration and end-to-end live authorization tests exist.
