# Persistent Paper Portfolio Ledger

The local dashboard now has a SQLite-backed paper-only portfolio.

## API

- `GET /api/v1/paper/portfolio`: virtual cash, cost-basis equity, positions, fees and realized P&L.
- `GET /api/v1/paper/trades`: newest simulated trades (up to 100).
- `POST /api/v1/paper/orders`: submits a risk-checked simulated order.

Order JSON fields: `idempotency_key`, `symbol`, `side` (`BUY` or `SELL`), `quantity`, `reference_price`, and `stop_price`.

The default virtual starting balance is ₹100,000. Set `AASHU_PAPER_DB` to choose another SQLite file path. The first initialization creates the virtual account; later starts reuse the same database. Use a new database file to reset the paper account. Keep this file private because it contains local trading records.

## Safety and accounting boundaries

- No broker, exchange, live market feed, or live order endpoint exists.
- BUY/SELL fills are simulated at the user-supplied reference price; this is not a market fill.
- Long-only: SELL cannot open or increase a short position.
- Existing per-order risk and portfolio drawdown checks are applied; the portfolio stores its starting-equity and peak-equity baselines.
- Idempotency keys prevent a repeated submission from executing twice.
- SQLite transactions serialize submissions and keep position/trade updates atomic.
- Positions are valued at average cost. Realized P&L is calculated when a long position is reduced or closed, net of the simulated sell fee.
- Unrealized P&L is explicitly unavailable until a trustworthy mark-price source is integrated. The displayed equity is cost-basis equity, not live net liquidation value.
- The local development server is loopback-only and unauthenticated; do not expose it to a network or the public internet.
- The current daily baseline is initialized with the account and is not automatically rolled at midnight. Daily reset policy and mark-to-market risk remain future work.

This is a software testing and learning facility, not investment advice or a profit system.
