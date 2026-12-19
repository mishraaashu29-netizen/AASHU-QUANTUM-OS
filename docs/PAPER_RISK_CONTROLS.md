# Paper Risk Controls

This milestone adds deterministic portfolio guardrails and an in-memory paper execution function.

## Default controls
- Per-trade stop-distance risk: 1% maximum, enforced by the existing risk gate.
- Maximum order notional: 10,000 default in the existing risk gate.
- Daily loss circuit breaker: 3% of day-start equity.
- Peak-to-current drawdown circuit breaker: 10%.
- Gross exposure: 100% of current equity by default.
- Explicit kill switch: blocks every simulated order.

## Paper execution contract
- Uses the supplied reference price as a simulated fill and charges a configurable fee.
- Returns a new account mapping; it does not mutate the input mapping.
- Does not persist state, fetch market prices, connect to a broker, or create live orders.
- Callers must supply current equity, day-start equity, peak equity and gross exposure accurately.
- This is a foundation primitive, not a complete portfolio ledger. Short-sale margin, mark-to-market valuation, realized/unrealized P&L, market hours, partial fills, slippage and durable audit storage remain future work.

## Safety
All results are PAPER_ONLY; live_order_created is always false. These defaults are engineering guardrails, not a recommendation or a guarantee against loss.
