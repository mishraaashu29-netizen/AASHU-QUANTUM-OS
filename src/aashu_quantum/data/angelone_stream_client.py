"""Authenticated Angel One Streaming 2.0 LTP client with safe lifecycle controls.

Requires the optional websocket-client package at runtime. No orders are sent.
"""
from __future__ import annotations

import json
import threading
import time
from typing import Any, Callable

from aashu_quantum.data.angelone_stream import parse_ltp_packet, AngelOneStreamPacketError

WS_URL = "wss://smartapisocket.angelone.in/smart-stream"
EXCHANGE_CODES = {"NSE": 1, "NFO": 2, "BSE": 3, "BFO": 4, "MCX": 5}


class AngelOneStreamError(ValueError):
    pass


class AngelOneLTPStream:
    """Background LTP stream; reconnects with bounded backoff and exposes latest ticks."""

    def __init__(self, auth_provider: Callable[[], dict[str, str]],
                 socket_factory: Callable[..., Any] | None = None,
                 clock: Callable[[], float] = time.time):
        self._auth_provider = auth_provider
        self._socket_factory = socket_factory
        self._clock = clock
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._socket: Any = None
        self._subscriptions: dict[str, list[str]] = {}
        self._latest: dict[str, dict[str, Any]] = {}
        self._state = "STOPPED"
        self._last_error: str | None = None
        self._last_message_at: float | None = None
        self._reconnects = 0

    @staticmethod
    def validate_subscriptions(value: Any) -> dict[str, list[str]]:
        if not isinstance(value, dict) or not value or len(value) > 5:
            raise AngelOneStreamError("subscriptions must contain 1 to 5 exchanges")
        clean: dict[str, list[str]] = {}
        total = 0
        for exchange, tokens in value.items():
            if exchange not in EXCHANGE_CODES or not isinstance(tokens, list) or not tokens:
                raise AngelOneStreamError("Each supported exchange needs a non-empty token list")
            normalized = []
            for token in tokens:
                if not isinstance(token, str) or not token.isdigit() or len(token) > 20:
                    raise AngelOneStreamError("Instrument tokens must be numeric strings")
                normalized.append(token)
                total += 1
            clean[exchange] = list(dict.fromkeys(normalized))
        if total > 1000:
            raise AngelOneStreamError("Maximum 1000 instrument tokens per connection")
        return clean

    def start(self, subscriptions: Any) -> dict[str, Any]:
        clean = self.validate_subscriptions(subscriptions)
        with self._lock:
            if self._thread and self._thread.is_alive():
                raise AngelOneStreamError("Stream is already running; stop it before changing subscriptions")
            self._subscriptions = clean
            self._latest.clear()
            self._last_error = None
            self._last_message_at = None
            self._reconnects = 0
            self._stop.clear()
            self._state = "CONNECTING"
            self._thread = threading.Thread(target=self._run, name="angelone-ltp-stream", daemon=True)
            self._thread.start()
        return self.status()

    def stop(self) -> dict[str, Any]:
        self._stop.set()
        with self._lock:
            sock = self._socket
        if sock is not None:
            try:
                sock.close()
            except Exception:
                pass
        thread = self._thread
        if thread and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=3)
        with self._lock:
            self._socket = None
            self._state = "STOPPED"
        return self.status()

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "provider": "ANGEL_ONE_SMARTAPI",
                "state": self._state,
                "connected": self._state == "CONNECTED",
                "mode": "LTP",
                "subscriptions": self._subscriptions,
                "latest_tick_count": len(self._latest),
                "last_message_at_epoch": self._last_message_at,
                "reconnect_count": self._reconnects,
                "last_error": self._last_error,
                "live_verified": bool(self._latest),
                "live_orders_enabled": False,
            }

    def latest(self, max_age_seconds: int = 10) -> dict[str, Any]:
        if isinstance(max_age_seconds, bool) or not isinstance(max_age_seconds, int) or not 1 <= max_age_seconds <= 300:
            raise AngelOneStreamError("max_age_seconds must be between 1 and 300")
        now = self._clock()
        with self._lock:
            ticks = list(self._latest.values())
        fresh = []
        for tick in ticks:
            age = now - (tick["received_at_epoch"])
            if 0 <= age <= max_age_seconds:
                fresh.append(tick)
        return {
            "provider": "ANGEL_ONE_SMARTAPI",
            "live_verified": bool(fresh),
            "stale": not bool(fresh),
            "max_age_seconds": max_age_seconds,
            "ticks": fresh,
        }

    def _factory(self):
        if self._socket_factory is not None:
            return self._socket_factory
        try:
            import websocket
        except ImportError as exc:
            raise AngelOneStreamError(
                "Install optional dependency websocket-client to enable live streaming"
            ) from exc
        return websocket.create_connection

    def _run(self):
        backoff = 1.0
        while not self._stop.is_set():
            try:
                auth = self._auth_provider()
                required = ("jwt", "api_key", "client_code", "feed_token")
                if any(not auth.get(key) for key in required):
                    raise AngelOneStreamError("Angel One session is not authenticated")
                headers = [
                    f"Authorization: Bearer {auth['jwt']}",
                    f"x-api-key: {auth['api_key']}",
                    f"x-client-code: {auth['client_code']}",
                    f"x-feed-token: {auth['feed_token']}",
                ]
                sock = self._factory()(WS_URL, header=headers, timeout=10)
                sock.settimeout(1)
                with self._lock:
                    self._socket = sock
                    self._state = "CONNECTED"
                    self._last_error = None
                subscribe = {
                    "action": 1,
                    "params": {
                        "mode": 1,
                        "tokenList": [
                            {"exchangeType": EXCHANGE_CODES[exchange], "tokens": tokens}
                            for exchange, tokens in self._subscriptions.items()
                        ],
                    },
                }
                sock.send(json.dumps(subscribe, separators=(",", ":")))
                backoff = 1.0
                last_heartbeat = self._clock()
                while not self._stop.is_set():
                    try:
                        message = sock.recv()
                    except Exception as exc:
                        if "timeout" in str(exc).lower() or "timed out" in str(exc).lower():
                            if self._clock() - last_heartbeat >= 30:
                                sock.send("ping")
                                last_heartbeat = self._clock()
                            continue
                        raise
                    if message in (None, ""):
                        raise AngelOneStreamError("Streaming connection closed by provider")
                    if isinstance(message, str):
                        if message.lower() == "pong":
                            last_heartbeat = self._clock()
                            continue
                        if message.lower() in {"ping", "pong"}:
                            continue
                        raise AngelOneStreamError("Unexpected text frame from streaming provider")
                    tick = parse_ltp_packet(message)
                    tick["received_at_epoch"] = self._clock()
                    key = f"{tick['exchange']}:{tick['token']}"
                    with self._lock:
                        if tick["exchange"] not in self._subscriptions or tick["token"] not in self._subscriptions[tick["exchange"]]:
                            continue
                        self._latest[key] = tick
                        self._last_message_at = tick["received_at_epoch"]
            except Exception as exc:
                if self._stop.is_set():
                    break
                with self._lock:
                    self._state = "RECONNECTING"
                    self._last_error = str(exc)[:180]
                    self._reconnects += 1
                self._stop.wait(backoff)
                backoff = min(backoff * 2, 30.0)
            finally:
                with self._lock:
                    sock = self._socket
                    self._socket = None
                if sock is not None:
                    try:
                        sock.close()
                    except Exception:
                        pass
        with self._lock:
            self._state = "STOPPED"
