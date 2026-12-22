# Autonomous Scanner V1

## Scope
This change adds a deterministic multi-symbol OHLCV candidate scanner. It is a research component, not an order executor and not a claim of predictive accuracy.

## Inputs and validation
- Accepts a mapping of symbol to chronological, closed OHLCV candle rows.
- Requires finite open/high/low/close/volume values, positive low, non-negative volume, and valid OHLC relationships.
- Requires at least 55 candles for a full EMA20/EMA50/RSI14/ATR14/volume-ratio report.
- Invalid symbols are isolated and returned in a rejected list; invalid data is never silently converted into a signal.

## Candidate scoring
- EMA20 versus EMA50 trend: +/-2.
- Close versus EMA20: +/-1.
- RSI14 supportive range: +1.
- Relative volume expansion: +/-1 based on candle direction.
- Score >=4 is BULLISH_CANDIDATE; score <=-3 is BEARISH_CANDIDATE; otherwise WAIT.

## Boundaries
- This is not yet connected to a live NSE universe feed or Android Home screen.
- It does not calculate order quantity, entry, stop loss, target, or place orders.
- The caller must supply fresh, correctly ordered, same-instrument OHLCV candles.
- Candidate labels are research rankings, not trade instructions.
- Integration into API, Android UI, data freshness checks and broker-independent paper execution remains subsequent work.

## Verification
Unit tests cover insufficient history, bullish trend classification, invalid candle rejection and per-symbol error isolation. CI must pass before this feature is called TESTED.
