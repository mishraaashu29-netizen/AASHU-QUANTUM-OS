# AASHU QUANTUM INFINITY — Multi-Market AI OS Plan

Status: implementation plan / not a release claim
Target: Android app + local Termux Python service
Default execution mode: PAPER
Live execution: disabled until explicit user opt-in, provider compliance checks, risk gate, and end-to-end verification.

## Product contract

AASHU QUANTUM INFINITY is a research and execution workstation, not a signal-selling bot. It must show the source, timestamp, freshness, market/session status, and confidence/limitations for every market input. Missing, stale, delayed, simulated, or unverified data must never be labelled LIVE. No trade is placed merely because an AI agent recommends it.

## Architecture

1. Android client: compact white/blue dashboard, market selector, research feed, chart, paper portfolio, broker setup, risk controls, connection diagnostics.
2. Termux local API: loopback-only FastAPI service; Android connects to 127.0.0.1 on the same device. Keep broker secrets and sessions out of UI logs and persistent SQLite.
3. Provider adapters: normalized OHLCV/quote/order-book/instrument metadata interfaces; each adapter reports capability, entitlement, timestamp, latency, and data quality.
4. Quant engine: EMA/RSI/ATR/VWAP, volatility, trend/range classification, support/resistance, market structure and strategy backtests. Indicators are evidence, not guaranteed predictions.
5. AI research council: technical analyst, macro/news analyst, bull case, bear case, quant analyst, and independent risk critic. AI output is structured research with cited inputs; it cannot bypass deterministic risk checks.
6. Portfolio/risk service: virtual cash ledger, positions, fees, slippage, margin estimates, max exposure, max daily loss, per-trade risk, cooldown, kill switch, and complete audit trail.
7. Execution gateway: PAPER adapter first; live broker adapters remain disabled by default and require a separate user confirmation for each activation and order.

## Market coverage and adapter boundaries

- India equities, index derivatives and commodities: broker-authorized APIs such as Angel One SmartAPI, subject to the account's enabled segments and API rules.
- Global equities/ETFs: a separate licensed data/broker adapter is required; Indian broker connectivity does not imply global access.
- Forex and gold: use a provider/broker that explicitly supports the required instruments and jurisdiction. Spot FX, exchange-traded currency derivatives, and XAUUSD are different products.
- Crypto: exchange-specific public/private APIs; paper mode must model fees, funding, spread and liquidation where applicable.
- Never scrape another trading app's screen or automate its taps. Use documented APIs and user-approved data sources only.

## Open-source components to evaluate and integrate selectively

- TauricResearch/TradingAgents (Apache-2.0): research-agent workflow reference. Keep it in the research layer; it is not a broker execution engine and needs model/data-provider credentials.
- freqtrade/freqtrade (GPL-3.0): crypto strategy/backtesting reference. Review license obligations before copying or linking code into a distributed app; prefer adapter/process isolation if needed.
- microsoft/qlib (MIT): quantitative research and model evaluation reference; likely better as an optional server-side research component than a heavy Android dependency.
- Jesse (license and current maintenance to be verified before adoption): strategy/backtesting concepts only until reviewed.
- Prefer a small, tested native engine for the Android/Termux core; do not import large frameworks wholesale without dependency, license, resource, and mobile compatibility review.

## Implementation sequence

### Phase 0 — Stabilize current project
- Review and reconcile open stacked PRs #37–#43 before merging; avoid parallel duplicate implementations.
- Confirm Python and Android CI, install/build the APK, and verify local API startup on a physical Android device.
- Preserve existing database and backups; use migrations, never overwrite user portfolio data.

### Phase 1 — Truthful market data foundation
- Finish Angel One read-only connection and LTP streaming work already proposed in PRs #38–#43.
- Add instrument-master synchronization and validation; do not prefill guessed tokens.
- Add feed heartbeat, stale-data detection, reconnect handling, timestamps, exchange/session state, and provider health.
- Implement normalized candle history only from a verified authorized source.

### Phase 2 — Paper trading engine
- Connect Add Virtual Funds to the backend paper ledger (the existing UI-only virtual balance is not sufficient).
- Simulate order lifecycle, partial fills, fees, spread, slippage, stop-loss, take-profit, and expiry/contract multipliers.
- Use deterministic replay tests and historical backtests; report simulated results separately from live results.

### Phase 3 — AI research
- Build structured multi-agent reports with source links and data timestamps.
- Include bull/bear disagreement, invalidation conditions, event risk, and risk critic veto.
- Add an offline technical-analysis fallback when no LLM key/network is available; never fabricate news or live prices.

### Phase 4 — All-market expansion
- Add each market only after its provider, license, symbol master, session calendar, fees, and data quality are validated.
- Keep market-specific contract rules in adapters; do not treat crypto, spot FX, equities, and options as interchangeable.

### Phase 5 — Live execution (last, opt-in)
- Implement only after paper trading passes acceptance tests and broker-specific compliance is satisfied.
- Require explicit live-mode enablement, visible account/environment banner, order preview, max quantity/value, stop/risk checks, idempotency, order-state reconciliation, and emergency kill switch.
- Never enable live orders by default or from an AI-only decision.

## Angel One / India-specific release gate

Angel One SmartAPI supports documented market-data WebSocket and order APIs. Its current notice says API order execution from 1 April 2026 requires requests to originate from the registered static IP. Confirm current SmartAPI account/app eligibility and static-IP registration before implementing or testing live order placement. Market-data access and order-execution permission are separate capabilities.

## Android / Termux reliability

- Treat Termux as a local development/runtime service, not a guaranteed 24/7 cloud server. Android may suspend or kill background processes.
- Provide a visible service status, reconnect action, foreground notification where appropriate, and clear recovery instructions.
- Do not claim continuous 24/7 monitoring unless uptime is measured and verified. For reliable always-on operation, move the service to a controlled server later while keeping Android as the client.

## Acceptance criteria

- No stale, mock, user-entered, or delayed price is labelled live.
- Every signal/research report shows instrument, venue, timeframe, timestamp, source, assumptions, invalidation, and risk.
- Paper ledger persists correctly across app/service restarts and reconciles every fill and fee.
- Backtest includes fees, slippage, look-ahead-bias controls, and out-of-sample validation.
- Live order path is disabled by default, separately permissioned, bounded by deterministic risk rules, and tested only with explicit user authorization.
- Android APK, Termux service, API contract, and physical-device workflow all pass documented tests before calling the build complete.

## References

- https://github.com/TauricResearch/TradingAgents
- https://github.com/freqtrade/freqtrade
- https://github.com/microsoft/qlib
- https://smartapi.angelone.in/docs/MarketData
- https://smartapi.angelone.com/faq
- https://smartapi.angelone.com/exchange-regulations
- https://developer.android.com/develop/background-work/services/fgs/timeout
