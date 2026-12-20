# Angel One historical candles and research report

## Endpoints

- `POST /api/v1/providers/angelone/candles` fetches authenticated historical OHLCV candles.
- `POST /api/v1/providers/angelone/research` fetches the same candles and returns a deterministic research summary.

Example request body:

    {
      "exchange": "NSE",
      "symboltoken": "26000",
      "timeframe": "5m",
      "fromdate": "2026-12-18 09:15",
      "todate": "2026-12-18 15:30"
    }

Supported timeframes: 1m, 3m, 5m, 10m, 15m, 30m, 1h, 1d. The implementation enforces the documented maximum date span per interval and validates every returned OHLCV candle.

## Research output

- EMA 20 and EMA 50
- VWAP when valid volume is present
- 20-candle support and resistance range
- Explainable bullish / bearish / WAIT decision
- No entry, stop-loss, targets or probability are fabricated.
- Fewer than 50 candles or missing volume produces WAIT.
- Historical candles are explicitly marked `AUTHENTICATED_HISTORICAL_OHLCV` and `live_verified: false`; historical data is not described as a live tick.

## Safety and limitations

- Read-only market-data integration. No broker orders are created.
- Heuristic analysis is not a validated profitable strategy and must be evaluated with realistic fees, slippage and out-of-sample tests.
- A real Angel One account is still required to verify credentials, permissions, instrument token mapping and actual response behavior.
- The API remains loopback-only; the Android app still needs integration and a running local Python service.
- Official SmartAPI historical data documentation: https://smartapi.angelone.in/docs/User
