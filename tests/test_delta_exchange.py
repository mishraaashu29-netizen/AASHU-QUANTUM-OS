import json
from aashu_quantum.data.delta_exchange import DeltaExchangePublic, DeltaExchangeError, BASE_URL


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return self.payload


def fake_opener(payloads, seen):
    def open_request(request, timeout=0):
        seen.append((request.full_url, timeout, request.get_method()))
        return FakeResponse(payloads.pop(0))
    return open_request


def test_delta_ticker_uses_public_endpoint_without_credentials():
    seen = []
    client = DeltaExchangePublic(fake_opener([{
        "success": True, "result": {
            "close": "65000.5", "mark_price": "65001", "spot_price": "64990",
            "high": "66000", "low": "64000", "volume": "1234", "oi": "88"
        }
    }], seen))
    result = client.ticker("BTCUSD")
    assert result["last_price"] == 65000.5
    assert result["live_verified"] is True
    assert result["live_orders_enabled"] is False
    assert result["data_kind"] == "LIVE_PUBLIC_TICKER"
    assert seen[0][0] == BASE_URL + "/v2/tickers/BTCUSD"
    assert seen[0][2] == "GET"


def test_delta_candles_normalize_ohlcv_and_limit():
    seen = []
    rows = [
        {"time": 1700000000 + i * 300, "open": "100", "high": "103",
         "low": "99", "close": "102", "volume": "5"}
        for i in range(3)
    ]
    client = DeltaExchangePublic(fake_opener([{"success": True, "result": rows}], seen))
    result = client.candles("BTCUSD", "5m", start=1699999000, end=1700001000, limit=2)
    assert result["candle_count"] == 2
    assert result["candles"][0]["open"] == 100
    assert result["candles"][-1]["volume"] == 5
    assert result["live_verified"] is True
    assert "resolution=5m" in seen[0][0]


def test_delta_rejects_bad_symbol_resolution_range_and_limit():
    client = DeltaExchangePublic()
    for call in (
        lambda: client.ticker("../BTC"),
        lambda: client.candles("BTCUSD", "10m"),
        lambda: client.candles("BTCUSD", "5m", start=200, end=100),
        lambda: client.candles("BTCUSD", "5m", limit=501),
    ):
        try:
            call()
        except DeltaExchangeError:
            pass
        else:
            raise AssertionError("invalid request was accepted")


def test_delta_status_is_public_read_only():
    status = DeltaExchangePublic().status()
    assert status["auth_required"] is False
    assert status["live_orders_enabled"] is False
    assert status["mode"] == "PUBLIC_READ_ONLY_MARKET_DATA"
