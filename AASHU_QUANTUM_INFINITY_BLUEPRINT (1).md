# AASHU QUANTUM INFINITY
## Hybrid Quantitative Research + Multi-Agent AI Trading OS

**Configuration**
- Architecture: Hybrid
- Markets: All supported markets (India + global), subject to data-provider availability and licensing
- Operating mode: Autonomous paper trading only
- Initial budget: ₹0
- Primary development: Android / Termux / GitHub
- Status: Architecture blueprint; implementation not yet verified

---

## 1. Product mission

Build a modular, testable trading research operating system that can ingest market data, calculate features, evaluate strategies, conduct reproducible backtests, generate explainable AI research, and execute simulated trades autonomously behind strict risk controls.

The system must not claim guaranteed returns, predictive certainty, institutional performance, or "world's most powerful" status. Performance claims require reproducible evidence.

## 2. Non-negotiable safety boundaries

1. Paper trading only by default. No live order placement in the initial release.
2. No broker/exchange API secrets, withdrawal permissions, or real-money credentials in source code, logs, issues, or commits.
3. Missing, stale, malformed, out-of-order, or contradictory data must fail closed.
4. Every order simulation passes through the Risk Gate.
5. A global kill switch must stop new simulated orders immediately.
6. AI agents are advisory/research components. They cannot bypass deterministic risk rules.
7. No self-modifying production code. AI may propose patches; tests, diff review, backup, and owner approval are required before applying.
8. All actions, signals, simulated orders, configuration changes, and model versions are auditable.
9. Backtests must account for fees, spread, slippage, latency assumptions, and realistic fill rules.
10. Avoid look-ahead bias, survivorship bias, data leakage, and overfitting. Report limitations clearly.

## 3. Repository structure

```text
AASHU-QUANTUM-OS/
├── README.md
├── LICENSE
├── .gitignore
├── requirements.txt
├── pyproject.toml
├── .env.example
├── docs/
│   ├── QUANTUM_INFINITY_BLUEPRINT.md
│   ├── ARCHITECTURE.md
│   ├── DATA_POLICY.md
│   ├── RISK_POLICY.md
│   ├── BACKTESTING_STANDARD.md
│   ├── API_CONTRACT.md
│   ├── SECURITY.md
│   └── ROADMAP.md
├── config/
│   ├── app.example.yaml
│   ├── markets.yaml
│   └── risk.example.yaml
├── src/
│   └── aashu_quantum/
│       ├── __init__.py
│       ├── main.py
│       ├── core/
│       │   ├── settings.py
│       │   ├── logging.py
│       │   ├── events.py
│       │   └── errors.py
│       ├── data/
│       │   ├── models.py
│       │   ├── validation.py
│       │   ├── adapters/
│       │   └── storage/
│       ├── features/
│       │   ├── indicators.py
│       │   ├── volatility.py
│       │   ├── market_structure.py
│       │   └── multi_timeframe.py
│       ├── strategies/
│       │   ├── base.py
│       │   ├── registry.py
│       │   └── examples/
│       ├── quant/
│       │   ├── backtest.py
│       │   ├── walk_forward.py
│       │   ├── monte_carlo.py
│       │   ├── metrics.py
│       │   └── validation.py
│       ├── agents/
│       │   ├── base.py
│       │   ├── council.py
│       │   ├── trend_agent.py
│       │   ├── smc_agent.py
│       │   ├── quant_agent.py
│       │   └── risk_critic.py
│       ├── risk/
│       │   ├── limits.py
│       │   ├── sizing.py
│       │   ├── exposure.py
│       │   ├── circuit_breaker.py
│       │   └── kill_switch.py
│       ├── execution/
│       │   ├── paper_broker.py
│       │   ├── orders.py
│       │   └── fills.py
│       ├── journal/
│       │   ├── trades.py
│       │   └── audit.py
│       ├── api/
│       │   ├── app.py
│       │   └── routes/
│       └── dashboard/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── safety/
│   └── fixtures/
├── scripts/
│   ├── termux_setup.sh
│   ├── run_tests.sh
│   └── start_local.sh
└── .github/
    └── workflows/
        └── ci.yml
```

This is the target layout, not a claim that all files or features already exist.

## 4. System architecture

### A. Data plane
- Provider adapters are plug-ins; no provider is assumed available for free.
- Canonical OHLCV bars include instrument, venue, timeframe, timezone-aware timestamp, OHLC, volume, and source metadata.
- Validate gaps, duplicates, impossible prices, timestamp ordering, and stale feeds.
- Store raw and normalized data separately.

### B. Feature and market-structure plane
- SMA/EMA, RSI, ATR, VWAP, volume features, volatility and returns.
- SMC primitives: swing highs/lows, BOS, CHOCH, FVG, order-block candidates, liquidity-sweep candidates.
- Every feature must be causal: it can only use information available at the decision timestamp.
- Multi-timeframe alignment must avoid using unfinished higher-timeframe candles.

### C. Strategy plane
- Deterministic strategy interface with versioned configuration.
- Each signal includes timestamp, instrument, direction, rationale, invalidation, stop, target, and data references.
- Strategies do not place orders directly.

### D. Quant research plane
- Event-driven backtester with realistic order/fill assumptions.
- Chronological train/validation/test splits and walk-forward evaluation.
- Include commissions, spread, slippage, partial fills, and market-hours constraints where relevant.
- Report trade count, expectancy, profit factor, Sharpe/Sortino where meaningful, max drawdown, exposure, turnover, and confidence intervals.
- Compare to simple baselines. Reject strategies that only work in-sample.

### E. Multi-agent AI research plane
- Trend Agent, SMC Agent, Quant Agent, Volatility Agent, News/Event Agent (only with sourced data), and Risk Critic.
- Agents return structured evidence, assumptions, confidence calibration status, and disagreement.
- A coordinator summarizes consensus and dissent.
- AI output is never allowed to override the deterministic Risk Gate.
- If an LLM provider/API is unavailable, deterministic local analysis still works.

### F. Risk and execution plane
- Risk limits: per-trade risk, daily loss, max drawdown, max open positions, instrument exposure, and correlated exposure.
- Reject trades on stale data, missing stop, invalid size, excessive spread, or breached limits.
- Paper broker simulates orders, fills, fees, slippage, and partial fills.
- Emergency stop disables new entries and records the reason.

### G. Governance and observability
- Immutable append-only audit events where feasible.
- Model/strategy registry with version, data range, configuration hash, and test report.
- Drift and anomaly monitoring; disable strategies when monitoring rules trigger.
- Reproducible run IDs and deterministic seeds for simulations.

## 5. API and dashboard target

Initial API endpoints (subject to implementation and tests):
- `GET /health`
- `GET /system/status`
- `GET /markets`
- `POST /research/scan`
- `POST /backtests`
- `GET /backtests/{run_id}`
- `GET /paper/portfolio`
- `GET /paper/orders`
- `GET /paper/trades`
- `POST /paper/kill-switch`
- `GET /audit/events`

All mutating endpoints must validate inputs and be local-only by default until authentication and deployment security are implemented.

## 6. Development phases

### Phase 0 — Repository and environment audit
- Inspect current Termux files and Git status.
- Make a dated backup before edits.
- Identify Python version and available package wheels.
- Establish minimal test runner before adding heavy dependencies.
- Do not replace or delete existing project files blindly.

### Phase 1 — Portable core
- Python package layout, configuration validation, logging, typed data contracts.
- Prefer standard library for the first core so Termux/Python 3.14 can run it.
- Add dependency pins only after verifying Android compatibility.

### Phase 2 — Data and deterministic features
- OHLCV schema, validation, indicators, volatility, market-structure primitives.
- Unit tests with hand-checked fixtures.

### Phase 3 — Backtesting
- No-look-ahead event-driven engine, fees/slippage, metrics, walk-forward tests.
- Synthetic data tests and known-answer tests.

### Phase 4 — Risk and paper broker
- Risk Gate, kill switch, simulated orders/fills, trade journal.
- Safety tests prove invalid trades are rejected.

### Phase 5 — AI agent council
- Structured agent contracts, evidence tracking, disagreement reporting.
- Optional model provider adapters; no mandatory paid API.

### Phase 6 — API and Android dashboard
- Local FastAPI service only after dependency compatibility is confirmed.
- Dashboard for system health, research, backtests, paper portfolio, and audit log.

### Phase 7 — CI and release
- GitHub Actions on supported Python versions.
- Unit, integration, safety, lint, and dependency checks.
- Release only when all required checks pass.

## 7. Initial acceptance criteria

- A clean install or documented Termux setup works on the declared Python version.
- `python -m pytest -q` passes in CI.
- No test uses future candles to generate earlier signals.
- Stale or invalid market data causes signal/order rejection.
- Risk Gate blocks orders that exceed limits.
- Kill switch prevents all new paper orders.
- Paper fills include configured fees and slippage.
- Every simulated trade has a reproducible explanation and audit record.
- No live trading capability is present in the initial build.
- Documentation distinguishes implemented, tested, and planned features.

## 8. Termux-specific engineering constraints

- Android ARM64 and Python 3.14 may lack prebuilt wheels for packages with native extensions.
- Do not assume pandas, numpy, or pydantic-core can be installed without compilation.
- Start with a standard-library core and lightweight tests; add FastAPI or numerical dependencies only after a verified install path.
- Do not run expensive compilation repeatedly without checking available storage, RAM, and build support.
- Use a virtual environment when feasible and keep generated data/logs outside source control.

## 9. Roadmap status vocabulary

- `PLANNED`: documented, not implemented.
- `IMPLEMENTED`: code exists, not yet fully verified.
- `TESTED`: automated tests pass for the stated scope.
- `VERIFIED`: behavior checked end-to-end with reproducible evidence.
- `BLOCKED`: a dependency, permission, data source, or environment issue prevents progress.

Never label a module complete merely because a file or placeholder exists.
