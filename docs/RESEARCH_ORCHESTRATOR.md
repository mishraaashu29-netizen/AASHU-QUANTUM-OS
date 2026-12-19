# Research Orchestrator

run_research_pipeline is the single coordination entry point for the current deterministic research modules.

## Flow
1. Preserve source provenance and check data status.
2. Fail closed for NO_DATA, STALE, FUTURE_TIMESTAMP, or NOT_CONFIGURED.
3. Optionally require live_verified=True; fresh data alone is not proof of a live feed.
4. Run the deterministic five-agent research council on accepted candles.
5. Optionally evaluate a caller-supplied paper-order request against portfolio guardrails. This is a decision only; no simulated fill or order is created.
6. Optionally run the event-driven backtester, but only when the caller explicitly supplies a strategy callback.

## Safety and limitations
- live_orders_enabled and paper_order_created remain false.
- No broker, exchange, live provider, LLM, scheduler, or autonomous execution is connected.
- Caller-supplied candles without provenance are labelled unverified.
- FRESH_UNVERIFIED snapshots are allowed for exploratory research unless strict live verification is requested.
- Risk checks are opt-in and require both an explicit PaperOrderRequest and account metrics.
- Backtest results depend on the supplied strategy and simulator assumptions; they are not forecasts or evidence of future profitability.
