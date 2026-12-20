# Multi-timeframe and SMC research

The Android home screen can request a read-only multi-timeframe report through:

    POST /api/v1/providers/angelone/multi-timeframe-research

Request:

    {"exchange":"NSE","symboltoken":"26000"}

The service requests authenticated historical candles from Angel One:
- 5m: previous 5 calendar days
- 15m: previous 20 calendar days
- 1h: previous 60 calendar days

The report requires all three timeframes. It compares EMA20/EMA50/VWAP decisions and requires a matching 15m OHLC swing-structure direction before returning a directional label. Any missing data, insufficient history, timeframe disagreement, or structure mismatch results in WAIT.

## SMC terminology used carefully

- BOS: latest close breaks the most recent confirmed swing high or low.
- CHOCH: a break against the prior sequence of higher highs/higher lows or lower highs/lower lows.
- FVG: a three-candle OHLC gap observation.

This is a simple reproducible OHLC heuristic. It does not inspect order-book liquidity, institutional orders, true order blocks, or hidden market participants. FVG/BOS/CHOCH are not proof of a trade edge.

No confidence percentage, entry, stop, or targets are invented. No broker orders are created. Historical candles are not labelled live ticks. Real-account validation and out-of-sample backtesting with fees/slippage remain required.
