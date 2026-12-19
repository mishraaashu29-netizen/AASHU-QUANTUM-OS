# Market Provider Integration Plan

Last reviewed: 2026-12-19

## Release principle

A provider is not considered connected until authentication, symbol mapping, timestamps, heartbeat, reconnect, rate limits, entitlement/licensing and repeatable integration tests pass. A recent timestamp alone does not prove that data is live. The app must continue to fail closed when a feed is missing, stale, malformed or unauthenticated.

## Candidate provider matrix

| Market scope | Candidate | Documented capability | Integration gate |
|---|---|---|---|
| NSE/BSE equities, indices and derivatives | Upstox API | Market Data Feed V3 WebSocket and full-market quote snapshots | User OAuth/token, exchange/instrument entitlements, subscription limits and approved display use |
| NSE/BSE equities, indices and derivatives | FYERS API | WebSocket symbol, index and market-depth updates | User OAuth/token, plan/segment permissions and rate limits |
| NSE/BSE/MCX | ICICI Direct Breeze | Historical data and streaming OHLC/WebSocket | ICICI account/API access and regulatory/static-IP requirements applicable to API trading |
| NSE/BSE/MCX | TrueData | Exchange-authorised real-time and historical data APIs | Commercial subscription, exchange permissions and redistribution/display licence |
| Crypto | CoinGecko Demo API | Free demo plan with request/monthly limits; market-data API | API key, quota monitoring and attribution/usage terms; not an order execution API |
| Forex and precious metals | Twelve Data | Forex and precious-metal rates, REST and streaming options | Free-tier quotas, symbol coverage, update frequency and display terms |
| Multi-market fallback candidate | SiftingIO | Advertises free tiers for equities, FX, crypto and commodities | Verify market-by-market exchange coverage, freshness, licensing, SLA and terms before production use |

## Official documentation to review

- Upstox Market Data Feed V3: https://upstox.com/developer/api-documentation/v3/get-market-data-feed/
- Upstox Full Market Quotes: https://upstox.com/developer/api-documentation/get-full-market-quote/
- FYERS Data Socket: https://fyers.in/api-docs/v3/api/websockets/data-socket/
- ICICI Direct Breeze: https://www.icicidirect.com/futures-and-options/api/breeze
- TrueData Market Data API: https://www.truedata.in/market-data-apis
- CoinGecko API pricing: https://www.coingecko.com/en/api/pricing
- Twelve Data Forex API: https://twelvedata.com/forex
- SiftingIO market data: https://sifting.io/free-market-data-api

## Decision for this milestone

No provider is enabled by default. The repository does not contain a user-authorized API token or exchange entitlement. Do not hard-code secrets, scrape broker apps, bypass subscriptions or represent delayed/demo data as exchange-real-time.

Recommended staged implementation:
1. Use one user-authorized Indian broker API for NIFTY/BANKNIFTY and the user's permitted NSE symbols.
2. Add a separately licensed crypto feed.
3. Add FX/metals only after confirming the provider's symbols, update cadence and free/paid quota.
4. Keep the provider interface normalized to timestamped OHLCV plus explicit quote snapshots, source identity, entitlement and freshness state.
5. Enable automatic paper research only after provider health and candle quality checks pass continuously.

## Required adapter contract

Every adapter must report:
- provider and account/entitlement identity (never credentials);
- symbol and exchange/instrument identifier;
- source timestamp and local receive timestamp;
- quote or candle type and timeframe;
- connection/heartbeat and reconnect state;
- sequence/duplicate/out-of-order detection;
- freshness state: NO_DATA, CONNECTING, FRESH_UNVERIFIED, VERIFIED, STALE, DISCONNECTED or ERROR;
- explicit live-verification evidence and licensing configuration.

FRESH_UNVERIFIED is never sufficient to label the app's quote as verified live data. Research and paper-order generation must stop on stale, invalid or disconnected data.

## Not implemented yet

This document is a research and implementation plan, not a connected provider. No market provider, live WebSocket, broker login, exchange entitlement or live trading is enabled by this commit.