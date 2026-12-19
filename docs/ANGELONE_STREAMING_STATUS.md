# Angel One Streaming 2.0 — implementation status

## Implemented

- Strict decoder for documented 51-byte LTP (mode 1) packets.
- Background WebSocket client using the official Streaming 2.0 endpoint.
- JWT/API-key/client-code/feed-token authentication headers.
- LTP subscribe message, text heartbeat every 30 seconds, reconnect with bounded exponential backoff.
- Numeric instrument token and exchange validation, up to 1,000 subscriptions per connection.
- Latest-tick cache and freshness filtering; stale/missing ticks are not marked live.
- Local API endpoints:
  - POST `/api/v1/providers/angelone/stream/start` with `{"subscriptions":{"NSE":["26000"]}}`
  - POST `/api/v1/providers/angelone/stream/stop`
  - GET `/api/v1/providers/angelone/stream/status`
  - GET `/api/v1/providers/angelone/stream/latest`
- Install streaming support with `pip install -e ".[streaming]" `.

## Limits and safety

- A real authenticated WebSocket session has not yet been tested with a user account.
- No static demo ticks are generated. The API marks data live only after receiving and decoding a real binary LTP packet.
- Quote (mode 2) and Snap Quote (mode 3) packet layouts are rejected until fully implemented.
- No broker order endpoints or order execution are enabled.
- Instrument token mapping still needs a verified instrument-master sync.
- Physical Android chart integration and end-to-end testing remain pending.
