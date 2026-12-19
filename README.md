# AASHU QUANTUM INFINITY

A modular quantitative research and multi-agent trading research OS. The initial release is **paper-trading only** and is designed for reproducible research, transparent risk controls, and auditable simulations.

> This repository is currently at its foundation stage. A documented blueprint is not proof that every planned module exists or has passed tests. See [Implementation Status](docs/IMPLEMENTATION_STATUS.md).

## Mission

Build a portable research platform that can validate market data, calculate causal market features, evaluate strategies, run realistic backtests, coordinate explainable research agents, and simulate trades behind deterministic risk controls.

## Non-negotiable boundaries

- Paper trading only. No real-money order execution.
- No broker credentials, API secrets, or withdrawal permissions in source control.
- Invalid, missing, stale, or contradictory data must fail closed.
- Every simulated order must pass a deterministic risk gate.
- AI agents may advise but cannot override risk controls.
- No guaranteed-return or unverified performance claims.
- Strategy results must account for fees, spread, slippage, and look-ahead bias.
- Changes must be tested and documented with honest status labels.

## Planned capabilities

1. Data ingestion and quality validation
2. Indicators, volatility, SMC and validated multi-timeframe aggregation
3. Strategy registry and reproducible backtesting
4. Risk gate, kill switch, and paper broker
5. Multi-agent research council
6. API, dashboard, trade journal, and audit trail
7. Validated OHLCV aggregation across supported timeframes
8. Automated tests and CI

## Development status

The GitHub repository initially contained the project blueprint only. The current foundation branch adds project documentation; it does not claim that the runtime engine or dashboard has been migrated here.

Status meanings:
- **PLANNED** — documented, not implemented.
- **IMPLEMENTED** — code exists, not fully verified.
- **TESTED** — automated tests pass for the stated scope.
- **VERIFIED** — end-to-end behavior checked with reproducible evidence.
- **BLOCKED** — an external dependency or environment issue prevents progress.

## Quick start

Runtime setup instructions will be added after the source tree is migrated and its dependencies are verified on supported platforms. Do not run guessed installation commands against an incomplete checkout.

## Repository map

- `AASHU_QUANTUM_INFINITY_BLUEPRINT (1).md` — original product and architecture blueprint
- `docs/ARCHITECTURE.md` — component boundaries and data flow
- `docs/IMPLEMENTATION_STATUS.md` — verified repository state and next work

## Contributions and safety

Do not add live trading endpoints, secrets, or unsafe automation. Changes affecting order simulation, sizing, portfolio accounting, or risk limits require tests and explicit documentation.
