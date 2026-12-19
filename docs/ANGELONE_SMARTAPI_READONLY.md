# Angel One SmartAPI — read-only integration

This first integration milestone adds an opt-in SmartAPI session to the loopback-only Python API. It does not place, modify, or cancel broker orders.

## What is implemented

- `GET /api/v1/providers/angelone/status` reports connection state.
- `POST /api/v1/providers/angelone/connect` authenticates using the user's SmartAPI API key, client code, PIN and current 6-digit TOTP.
- `POST /api/v1/providers/angelone/quote` requests LTP, OHLC or FULL quote data for up to 50 instrument tokens.
- `POST /api/v1/providers/angelone/disconnect` clears the in-memory session.
- API key, PIN, TOTP and session tokens are not written to files or SQLite. The API key and session tokens remain in process memory until disconnect or process restart.
- Broker order endpoints are not implemented or enabled.

## Connect payload

Send the following JSON to the local API. Do not paste credentials into GitHub issues, source code, screenshots, or ChatGPT messages.

    {
      "api_key": "YOUR_SMARTAPI_KEY",
      "client_code": "YOUR_ANGEL_ONE_CLIENT_CODE",
      "pin": "YOUR_ANGEL_ONE_PIN",
      "totp": "CURRENT_6_DIGIT_TOTP",
      "client_local_ip": "YOUR_DEVICE_LOCAL_IP",
      "client_public_ip": "YOUR_PUBLIC_IP",
      "mac_address": "AA:BB:CC:DD:EE:FF"
    }

Network identity fields are required by SmartAPI request headers. Use the actual values for the device/network running the Python API; example values above are placeholders and must not be copied.

## Quote payload

    {
      "mode": "FULL",
      "exchange_tokens": {
        "NSE": ["3045"]
      }
    }

Tokens are Angel One instrument tokens, not display symbols. Use the official daily instrument master to resolve the correct exchange/token pair before requesting quotes. The quote response is marked live only when Angel One returns a successful authenticated response.

## User setup still required

1. Create/register a SmartAPI app in the official Angel One SmartAPI portal and obtain its API key.
2. Enable/configure the authenticator/TOTP as required by Angel One.
3. Enter credentials only into the future in-app secure connection form or a trusted local API client. Never send PIN, TOTP, API key or JWT/feed token to support chats.
4. Ensure the API runs on the same trusted device/network context used for the request. This API intentionally binds to loopback only.

## Important limitations

- This commit adds the Python API connector, not the Android connection form yet.
- No real account was available to perform a live authentication or market-data test.
- The in-memory session is process-local and will be lost when the Python API restarts. The user must reconnect.
- This milestone does not implement WebSocket streaming, candle history, instrument-master synchronization, or Android credential UI.
- No automatic trading or live broker orders are enabled. Paper trading remains separate.

## Official references

- SmartAPI documentation: https://smartapi.angelone.in/docs
- Live Market Data API: https://smartapi.angelone.in/docs/MarketData
- Authentication and session flow: https://smartapi.angelone.in/docs/User
