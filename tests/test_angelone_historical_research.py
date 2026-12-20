import json
from datetime import datetime, timedelta, timezone

import pytest

from aashu_quantum.data.angelone import AngelOneError, AngelOneSmartAPI
from aashu_quantum.research.angelone_report import analyze_verified_candles


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self):
        return self.payload


def make_api(opener):
    api = AngelOneSmartAPI(opener=opener)
    api._session = {"api_key": "test", "client_code": "test", "jwt": "test",
                    "feed_token": "test", "local_ip": "192.168.1.2",
                    "public_ip": "203.0.113.10", "mac": "AA:BB:CC:DD:EE:FF"}
    api._connected_at = 1.0
    return api


def rows(count=55):
    start = datetime(2026, 12, 18, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    result = []
    for i in range(count):
        close = 100.0 + i
        result.append([(start + timedelta(minutes=i)).isoformat(),
                       close - 0.2, close + 1, close - 1, close, 1000 + i])
    return result


def test_historical_candles_request_and_provenance():
    calls = []
    def opener(request, timeout):
        calls.append((request.full_url, json.loads(request.data)))
        return FakeResponse({"status": True, "data": rows()})
    result = make_api(opener).historical_candles({
        "exchange": "NSE", "symboltoken": "26000", "timeframe": "5m",
        "fromdate": "2026-12-18 09:15", "todate": "2026-12-18 15:30"})
    assert result["candle_count"] == 55
    assert result["live_verified"] is False
    assert result["data_kind"] == "AUTHENTICATED_HISTORICAL_OHLCV"
    assert calls[0][1]["interval"] == "FIVE_MINUTE"
    assert calls[0][0].endswith("/historical/v1/getCandleData")


def test_historical_candles_rejects_bad_token_before_network():
    api = make_api(lambda *args, **kwargs: pytest.fail("network must not be called"))
    with pytest.raises(AngelOneError, match="numeric"):
        api.historical_candles({"exchange": "NSE", "symboltoken": "NIFTY",
            "timeframe": "1m", "fromdate": "2026-12-18 09:15",
            "todate": "2026-12-18 10:15"})


def test_historical_candles_requires_session():
    with pytest.raises(AngelOneError, match="Connect Angel One"):
        AngelOneSmartAPI().historical_candles({})


def test_short_sample_returns_wait():
    candles = [{"timestamp": f"2026-12-18T09:{i:02d}:00+05:30",
                "open": 100, "high": 101, "low": 99, "close": 100, "volume": 10}
               for i in range(10)]
    report = analyze_verified_candles(candles, timeframe="1m")
    assert report["decision"] == "WAIT"
    assert report["status"] == "INSUFFICIENT_DATA"


def test_missing_volume_withholds_directional_call():
    start = datetime(2026, 12, 18, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    candles = []
    for i in range(55):
        close = 100 + i
        candles.append({"timestamp": (start + timedelta(minutes=i)).isoformat(),
                        "open": close - .2, "high": close + 1,
                        "low": close - 1, "close": close})
    report = analyze_verified_candles(candles, timeframe="1m")
    assert report["decision"] == "WAIT"
    assert report["bias"] == "VOLUME_UNAVAILABLE"
    assert report["confidence"] is None
