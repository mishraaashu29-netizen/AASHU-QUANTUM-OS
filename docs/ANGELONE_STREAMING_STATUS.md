# Angel One Streaming 2.0 — implementation status

This change adds a strict, dependency-free decoder for the documented 51-byte
LTP (mode 1) packet. It decodes the exchange type, numeric instrument token,
sequence number, exchange timestamp (milliseconds), and paise-scaled LTP.

## Deliberate limits

- This is a packet-parser foundation, **not a connected live feed**.
- No WebSocket connection, authentication handshake, heartbeat, reconnect loop,
  subscription manager, or Android chart feed is enabled by this change.
- Quote (mode 2) and Snap Quote (mode 3) packets are rejected rather than
  guessed or partially decoded.
- The app must mark data live only after a real authenticated stream packet is
  received and its exchange timestamp passes freshness checks.
- No broker orders are supported.

Next implementation stages: authenticated WebSocket lifecycle, 30-second
heartbeat, reconnect/backoff, subscribe/unsubscribe validation, latest-tick
cache with stale-data detection, and Android chart integration.
