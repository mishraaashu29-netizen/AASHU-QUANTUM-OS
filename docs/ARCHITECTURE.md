# System Architecture

## Design principles

- **Research before execution:** signals are research outputs; strategies never place orders directly.
- **Deterministic safety:** the risk gate and kill switch are deterministic and cannot be bypassed by an agent or model.
- **Causal data:** a decision at time *t* may only use information available at or before *t*.
- **Provider-neutral data:** market adapters are optional and must disclose source, licensing, timestamps, and freshness.
- **Reproducibility:** runs record strategy version, configuration, data range, assumptions, and random seed.
- **Honest observability:** distinguish planned, implemented, tested, and verified behavior.

## Logical layers

```text
Market Data Providers
        |
        v
Adapters -> Canonical OHLCV -> Data Quality Gate -> Storage
                                      |
                                      v
                             Feature / Structure Layer
                         Indicators, volatility, SMC, MTF
                                      |
                                      v
                              Strategy Research
                                      |
                         +------------+------------+
                         |                         |
                         v                         v
                  Quant Backtester          Agent Council
                         |                         |
                         +------------+------------+
                                      |
                                      v
                               Risk Gate
                          /               \
                    reject                 approve
                      |                      |
                 Audit Event           Paper Broker
                                             |
                                       Trade Journal
                                             |
                                       API / Dashboard
```

## Component contracts

### Data plane
Canonical bars should include instrument, venue, timeframe, timezone-aware timestamp, OHLCV, source identifier, and ingestion metadata. Validation rejects invalid OHLC relationships, duplicate or out-of-order timestamps, non-finite values, and stale data.

### Feature plane
Features include EMA/SMA, RSI, ATR, VWAP, returns, volatility, swing structure, BOS, CHOCH, FVG, order-block candidates, and liquidity-sweep candidates. Every feature must document its lookback and confirmation delay. Higher-timeframe features must not expose unfinished candles.

### Strategy plane
A strategy emits a structured research signal with instrument, timestamp, direction, rationale, invalidation, stop/target references, configuration version, and source-data references. It does not execute orders.

### Quant plane
Backtests must be chronological and include fees, spread, slippage, fill assumptions, and relevant market-hours constraints. Report sample size, expectancy, profit factor, drawdown, exposure, turnover, and uncertainty where meaningful. Compare against simple baselines and disclose limitations.

### Agent plane
Agents return structured evidence, assumptions, confidence status, and dissent. Agents are advisory. Their output cannot modify risk limits or bypass the risk gate. Deterministic fallback behavior must remain available if an external model service is unavailable.

### Risk and paper execution
The risk gate checks data freshness, stop validity, position sizing, per-trade risk, daily loss, drawdown, position count, and exposure limits. The paper broker simulates fills and costs only. A kill switch blocks new simulated entries and writes an audit event.

### Governance
Record signal, decision, order, fill, rejection, configuration, and model-version events. Sensitive values must be redacted. Secrets must be supplied through secure runtime configuration, never committed.

## Deployment boundary

The first target is a local Android/Termux development environment. A local API must bind to loopback by default. Public deployment requires authentication, transport security, rate limits, secret management, and a separate security review.
