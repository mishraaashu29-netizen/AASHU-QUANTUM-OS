import io
import json

import pytest

from aashu_quantum.api import server


def request(app, method, path, payload=None):
    body = b"" if payload is None else json.dumps(payload).encode()
    captured = {}

    def start_response(status, headers):
        captured["status"] = status

    result = b"".join(app({
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "CONTENT_TYPE": "application/json",
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
    }, start_response))
    return captured["status"], json.loads(result)


class FakeStream:
    def __init__(self):
        self.started = None
        self.stopped = False

    def status(self):
        return {"state": "STOPPED", "live_verified": False, "live_orders_enabled": False}

    def latest(self):
        return {"ticks": [], "live_verified": False, "stale": True}

    def start(self, subscriptions):
        if not isinstance(subscriptions, dict) or not subscriptions:
            raise ValueError("subscriptions must be a non-empty object")
        if any(not isinstance(tokens, list) or not tokens or any(
            not isinstance(token, str) or not token.isdigit() for token in tokens
        ) for tokens in subscriptions.values()):
            raise ValueError("subscriptions must contain numeric token lists")
        self.started = subscriptions
        return {"state": "CONNECTING", "live_verified": False}

    def stop(self):
        self.stopped = True
        return {"state": "STOPPED", "live_verified": False}


def test_stream_status_and_latest_routes_are_read_only(monkeypatch):
    stream = FakeStream()
    monkeypatch.setattr(server, "ANGELONE_STREAM", stream)
    app = server.create_app(":memory:")

    status, state = request(app, "GET", "/api/v1/providers/angelone/stream/status")
    assert status == "200 OK"
    assert state["live_verified"] is False
    assert state["live_orders_enabled"] is False

    status, latest = request(app, "GET", "/api/v1/providers/angelone/stream/latest")
    assert status == "200 OK"
    assert latest == {"ticks": [], "live_verified": False, "stale": True}


def test_stream_start_requires_authenticated_session(monkeypatch):
    stream = FakeStream()
    monkeypatch.setattr(server, "ANGELONE_STREAM", stream)

    def no_session():
        raise server.AngelOneError("Connect Angel One first")

    monkeypatch.setattr(server.SESSION, "stream_credentials", no_session)
    app = server.create_app(":memory:")
    status, body = request(app, "POST", "/api/v1/providers/angelone/stream/start",
                           {"subscriptions": {"NSE": ["26000"]}})
    assert status == "400 Bad Request"
    assert body["error"] == "ANGELONE_REQUEST_FAILED"
    assert stream.started is None


def test_stream_start_passes_only_validated_exchange_subscription(monkeypatch):
    stream = FakeStream()
    monkeypatch.setattr(server, "ANGELONE_STREAM", stream)
    monkeypatch.setattr(server.SESSION, "stream_credentials", lambda: {
        "api_key": "test", "client_code": "test", "jwt": "test", "feed_token": "test",
    })
    app = server.create_app(":memory:")
    status, body = request(app, "POST", "/api/v1/providers/angelone/stream/start",
                           {"subscriptions": {"NSE": ["26000"]}})
    assert status == "200 OK"
    assert body["state"] == "CONNECTING"
    assert stream.started == {"NSE": ["26000"]}


@pytest.mark.parametrize("subscriptions", [None, {}, {"NSE": ["not-a-token"]}])
def test_stream_start_rejects_invalid_subscriptions(monkeypatch, subscriptions):
    stream = FakeStream()
    monkeypatch.setattr(server, "ANGELONE_STREAM", stream)
    monkeypatch.setattr(server.SESSION, "stream_credentials", lambda: {
        "api_key": "test", "client_code": "test", "jwt": "test", "feed_token": "test",
    })
    app = server.create_app(":memory:")
    status, body = request(app, "POST", "/api/v1/providers/angelone/stream/start",
                           {"subscriptions": subscriptions})
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"
    assert stream.started is None


def test_stream_stop_route_stops_worker(monkeypatch):
    stream = FakeStream()
    monkeypatch.setattr(server, "ANGELONE_STREAM", stream)
    app = server.create_app(":memory:")
    status, body = request(app, "POST", "/api/v1/providers/angelone/stream/stop", {})
    assert status == "200 OK"
    assert body["state"] == "STOPPED"
    assert stream.stopped is True
