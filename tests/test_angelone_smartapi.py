import json
from io import BytesIO

import pytest

from aashu_quantum.data.angelone import AngelOneError, AngelOneSmartAPI


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


def test_connect_keeps_tokens_in_memory_and_quote_is_read_only():
    calls = []

    def opener(request, timeout):
        calls.append((request.full_url, json.loads(request.data or b"{}"), request.headers))
        if request.full_url.endswith("/loginByPassword"):
            return FakeResponse({"status": True, "data": {"jwtToken": "jwt-demo", "feedToken": "feed-demo"}})
        return FakeResponse({"status": True, "data": {"fetched": [{"ltp": "25000"}]}})

    api = AngelOneSmartAPI(opener=opener)
    status = api.connect({
        "api_key": "demo-key", "client_code": "demo-client", "pin": "demo-pin",
        "totp": "123456", "client_local_ip": "192.168.1.2",
        "client_public_ip": "203.0.113.10", "mac_address": "AA:BB:CC:DD:EE:FF",
    })
    assert status["connected"] is True
    assert status["credentials_persisted"] is False
    quote = api.quote({"mode": "FULL", "exchange_tokens": {"NSE": ["99926000"]}})
    assert quote["live_verified"] is True
    assert quote["data"]["fetched"][0]["ltp"] == "25000"
    assert "demo-pin" in str(calls[0][1])
    assert calls[1][2]["Authorization"] == "Bearer jwt-demo"
    api.disconnect()
    assert api.status()["connected"] is False


def test_connect_rejects_invalid_totp_before_network_call():
    api = AngelOneSmartAPI(opener=lambda *args, **kwargs: pytest.fail("network must not be called"))
    with pytest.raises(AngelOneError, match="TOTP"):
        api.connect({
            "api_key": "k", "client_code": "c", "pin": "p", "totp": "123",
            "client_local_ip": "192.168.1.2", "client_public_ip": "203.0.113.10",
            "mac_address": "AA:BB:CC:DD:EE:FF",
        })


def test_quote_requires_connected_session():
    api = AngelOneSmartAPI()
    with pytest.raises(AngelOneError, match="Connect Angel One"):
        api.quote({"mode": "LTP", "exchange_tokens": {"NSE": ["3045"]}})


def test_quote_rejects_non_numeric_tokens():
    api = AngelOneSmartAPI()
    api._session = {"api_key": "k", "client_code": "c", "jwt": "j", "feed_token": "f",
                    "local_ip": "192.168.1.2", "public_ip": "203.0.113.10", "mac": "AA:BB:CC:DD:EE:FF"}
    api._connected_at = 1
    with pytest.raises(AngelOneError, match="numeric"):
        api.quote({"mode": "LTP", "exchange_tokens": {"NSE": ["SBIN-EQ"]}})
