# Risk-Budget Position Sizing

The paper-only sizing endpoint converts a user-supplied account equity, entry, stop and side into a conservative quantity.

## API

`POST /api/v1/risk/position-size`

Example request:

```json
{
  "equity": 100000,
  "entry_price": 100,
  "stop_price": 98,
  "side": "BUY",
  "risk_fraction": 0.01,
  "max_notional": 10000,
  "quantity_step": 1
}
```

The example's risk budget is 1,000, but the 10,000 notional cap limits quantity to 100 units. The stop distance is 2 per unit, so estimated stop-distance risk is 200. (If equity is 10,000 instead, the 1% risk budget is 100 and quantity is 50.)

- Quantity is the smaller of the risk-budget quantity and notional-cap quantity.
- Quantity is rounded down to the requested positive quantity step; use a fractional step only where the instrument supports it.
- Risk fraction is bounded to 2% maximum; default is 1%.
- Invalid prices, wrong-side stops, non-finite values and a budget too small for one quantity step fail closed.
- All inputs are user-supplied and unverified. The calculator does not fetch prices, persist an order, or submit any order.
- Fees, spread, slippage, gaps and stop execution uncertainty are not included; actual loss can exceed the estimate.

This is a calculation helper, not financial advice or a promise of maximum loss.
