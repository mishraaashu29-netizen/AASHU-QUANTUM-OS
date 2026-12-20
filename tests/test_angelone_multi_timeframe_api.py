import io
import json
from datetime import datetime, timedelta, timezone

from aashu_quantum.api import server


def call(app, path, payload):
    body = json.dumps(payload).encode()
    status = {}
    def start_response(value, headers):
        status["value"] = value
    result = b"".join(app({
        "REQUEST_METHOD": "POST", "PATH_INFO": path,
        "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
    }, start_response))
    return status["value"], json.loads(result)


def candle_rows(count=65, trend=0.2):
    start = datetime(2026, 12, 1, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    rows = []
    for i in range(count):
        close = 100 + i * trend + (i % 6) * 0.3
        rows.append({
            "timestamp": (start + timedelta(minutes=i * 5)).isoformat(),
            "open": close - .1, "high": close + .8,
            "low": close - .8, "close": close, "volume": 1000 + i,
        })
    return rows


def test_verified_multi_timeframe_endpoint_fetches_all_three_frames(monkeypatch):
    requested = []
    def fake_candles(payload):
        requested.append(payload["timeframe"])
        return {
            "provider": "ANGEL_ONE_SMARTAPI",
            "data_kind": "AUTHENTICATED_HISTORICAL_OHLCV",
            "live_verified": False,
            "candle_count": 65,
            "candles": candle_rows(trend=-0.2 if payload["timeframe"] == "1h" else 0.2),
        }
    monkeypatch.setattr(server.SESSION, "historical_candles", fake_candles)
    app = server.create_app(":memory:")
    status, report = call(app, "/api/v1/providers/angelone/multi-timeframe-research",
                          {"exchange": "NSE", "symboltoken": "26000"})
    assert status == "200 OK"
    assert requested == ["5m", "15m", "1h"]
    assert set(report["timeframes"]) == {"5m", "15m", "1h"}
    assert report["decision"] == "WAIT"
    assert report["market_data"]["source_by_timeframe"]["5m"]["live_verified"] is False
    assert report["live_orders_enabled"] is False


def test_verified_multi_timeframe_endpoint_requires_token():
    app = server.create_app(":memory:")
    status, report = call(app, "/api/v1/providers/angelone/multi-timeframe-research",
                          {"exchange": "NSE"})
    assert status == "400 Bad Request"
    assert report["error"] == "INVALID_REQUEST"
