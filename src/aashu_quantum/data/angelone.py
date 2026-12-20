"""Opt-in, read-only Angel One SmartAPI session. Secrets stay in process memory only."""
from __future__ import annotations

import ipaddress
from datetime import datetime
import json
import re
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = "https://apiconnect.angelone.in"
LOGIN_PATH = "/rest/auth/angelbroking/user/v1/loginByPassword"
QUOTE_PATH = "/rest/secure/angelbroking/market/v1/quote/"
CANDLE_PATH = "/rest/secure/angelbroking/historical/v1/getCandleData"
CANDLE_INTERVALS = {"1m": ("ONE_MINUTE", 30), "3m": ("THREE_MINUTE", 60), "5m": ("FIVE_MINUTE", 100), "10m": ("TEN_MINUTE", 100), "15m": ("FIFTEEN_MINUTE", 200), "30m": ("THIRTY_MINUTE", 200), "1h": ("ONE_HOUR", 400), "1d": ("ONE_DAY", 2000)}
ALLOWED_MODES = {"LTP", "OHLC", "FULL"}
MAX_TOKENS = 50


class AngelOneError(ValueError):
    pass


class AngelOneSmartAPI:
    """A single-process session; never writes API keys, PINs, TOTP or tokens to disk."""

    def __init__(self, opener=urlopen):
        self._opener = opener
        self._session: dict[str, str] | None = None
        self._connected_at: float | None = None

    @property
    def connected(self) -> bool:
        return bool(self._session and self._connected_at)

    def status(self) -> dict[str, Any]:
        return {
            "provider": "ANGEL_ONE_SMARTAPI",
            "connected": self.connected,
            "mode": "READ_ONLY_MARKET_DATA",
            "credentials_persisted": False,
            "live_orders_enabled": False,
            "session_started_at": self._connected_at,
        }

    @staticmethod
    def _valid_ip(value: Any, label: str) -> str:
        try:
            return str(ipaddress.ip_address(str(value)))
        except ValueError as exc:
            raise AngelOneError(f"{label} must be a valid IP address") from exc

    @staticmethod
    def _post(path: str, body: dict[str, Any], headers: dict[str, str], opener=urlopen) -> dict[str, Any]:
        request = Request(
            BASE_URL + path,
            data=json.dumps(body, separators=(",", ":")).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json", **headers},
            method="POST",
        )
        try:
            with opener(request, timeout=12) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise AngelOneError(f"Angel One HTTP error ({exc.code})") from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise AngelOneError("Angel One service is unreachable; try again later") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AngelOneError("Angel One returned an invalid response") from exc
        if not isinstance(payload, dict) or payload.get("status") is not True:
            message = payload.get("message", "Authentication or request failed") if isinstance(payload, dict) else "Invalid response"
            raise AngelOneError(str(message)[:180])
        return payload

    def connect(self, payload: dict[str, Any]) -> dict[str, Any]:
        required = ("api_key", "client_code", "pin", "totp", "client_local_ip", "client_public_ip", "mac_address")
        if any(not isinstance(payload.get(key), str) or not payload[key].strip() for key in required):
            raise AngelOneError("API key, client code, PIN, current TOTP and device network details are required")
        if not re.fullmatch(r"\d{6}", payload["totp"]):
            raise AngelOneError("TOTP must contain 6 digits")
        local_ip = self._valid_ip(payload["client_local_ip"], "Client local IP")
        public_ip = self._valid_ip(payload["client_public_ip"], "Client public IP")
        mac = payload["mac_address"].strip()
        if len(mac) > 32 or not re.fullmatch(r"[0-9A-Fa-f:-]{12,17}", mac):
            raise AngelOneError("MAC address format is invalid")
        api_key = payload["api_key"].strip()
        client_code = payload["client_code"].strip()
        headers = {
            "X-PrivateKey": api_key, "X-UserType": "USER", "X-SourceID": "WEB",
            "X-ClientLocalIP": local_ip, "X-ClientPublicIP": public_ip, "X-MACAddress": mac,
        }
        result = self._post(LOGIN_PATH, {
            "clientcode": client_code, "password": payload["pin"], "totp": payload["totp"],
        }, headers, self._opener)
        data = result.get("data") or {}
        if not all(isinstance(data.get(key), str) and data[key] for key in ("jwtToken", "feedToken")):
            raise AngelOneError("Angel One login succeeded but returned incomplete session tokens")
        self._session = {
            "api_key": api_key, "client_code": client_code,
            "jwt": data["jwtToken"], "feed_token": data["feedToken"],
            "local_ip": local_ip, "public_ip": public_ip, "mac": mac,
        }
        self._connected_at = time.time()
        return self.status()

    def stream_credentials(self) -> dict[str, str]:
        """Return in-memory credentials only to the local streaming worker."""
        if not self.connected or not self._session:
            raise AngelOneError("Connect Angel One first")
        return {
            "api_key": self._session["api_key"],
            "client_code": self._session["client_code"],
            "jwt": self._session["jwt"],
            "feed_token": self._session["feed_token"],
        }

    def disconnect(self) -> dict[str, Any]:
        self._session = None
        self._connected_at = None
        return self.status()

    def quote(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.connected or not self._session:
            raise AngelOneError("Connect Angel One first")
        mode = payload.get("mode", "FULL")
        tokens = payload.get("exchange_tokens")
        if mode not in ALLOWED_MODES:
            raise AngelOneError("mode must be LTP, OHLC or FULL")
        if not isinstance(tokens, dict) or not tokens or len(tokens) > 5:
            raise AngelOneError("exchange_tokens must map exchanges to token arrays")
        clean: dict[str, list[str]] = {}
        count = 0
        for exchange, values in tokens.items():
            if exchange not in {"NSE", "NFO", "BSE", "BFO", "MCX"} or not isinstance(values, list):
                raise AngelOneError("Unsupported exchange or invalid token list")
            normalized = []
            for token in values:
                if not isinstance(token, str) or not re.fullmatch(r"\d{1,20}", token):
                    raise AngelOneError("Instrument tokens must be numeric strings")
                normalized.append(token)
                count += 1
            if normalized:
                clean[exchange] = normalized
        if not clean or count > MAX_TOKENS:
            raise AngelOneError("Request between 1 and 50 instrument tokens")
        s = self._session
        headers = {
            "Authorization": f"Bearer {s['jwt']}", "X-PrivateKey": s["api_key"],
            "X-UserType": "USER", "X-SourceID": "WEB",
            "X-ClientLocalIP": s["local_ip"], "X-ClientPublicIP": s["public_ip"],
            "X-MACAddress": s["mac"],
        }
        result = self._post(QUOTE_PATH, {"mode": mode, "exchangeTokens": clean}, headers, self._opener)
        return {
            "provider": "ANGEL_ONE_SMARTAPI", "mode": mode,
            "received_at_epoch": time.time(), "live_verified": True,
            "data": result.get("data"),
        }


    def historical_candles(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Fetch authenticated historical OHLCV candles; never labels history as real-time."""
        if not self.connected or not self._session:
            raise AngelOneError("Connect Angel One first")
        exchange = payload.get("exchange")
        token = payload.get("symboltoken")
        timeframe = payload.get("timeframe")
        fromdate = payload.get("fromdate")
        todate = payload.get("todate")
        if exchange not in {"NSE", "NFO", "BSE", "BFO", "MCX"}:
            raise AngelOneError("Unsupported exchange")
        if not isinstance(token, str) or not re.fullmatch(r"\\d{1,20}", token):
            raise AngelOneError("symboltoken must be a numeric instrument token")
        if timeframe not in CANDLE_INTERVALS:
            raise AngelOneError("Unsupported timeframe")
        if not isinstance(fromdate, str) or not isinstance(todate, str):
            raise AngelOneError("fromdate and todate must use YYYY-MM-DD HH:MM")
        try:
            start = datetime.strptime(fromdate, "%Y-%m-%d %H:%M")
            end = datetime.strptime(todate, "%Y-%m-%d %H:%M")
        except ValueError as exc:
            raise AngelOneError("fromdate and todate must use YYYY-MM-DD HH:MM") from exc
        if start >= end:
            raise AngelOneError("fromdate must be earlier than todate")
        interval, max_days = CANDLE_INTERVALS[timeframe]
        if (end - start).days > max_days:
            raise AngelOneError(f"{timeframe} request exceeds Angel One limit of {max_days} days")
        s = self._session
        headers = {
            "Authorization": f"Bearer {s['jwt']}", "X-PrivateKey": s["api_key"],
            "X-UserType": "USER", "X-SourceID": "WEB",
            "X-ClientLocalIP": s["local_ip"], "X-ClientPublicIP": s["public_ip"],
            "X-MACAddress": s["mac"],
        }
        result = self._post(CANDLE_PATH, {
            "exchange": exchange, "symboltoken": token, "interval": interval,
            "fromdate": fromdate, "todate": todate,
        }, headers, self._opener)
        raw = result.get("data")
        if not isinstance(raw, list):
            raise AngelOneError("Angel One candle response has no data array")
        candles = []
        for index, item in enumerate(raw):
            if not isinstance(item, list) or len(item) != 6:
                raise AngelOneError(f"Angel One candle {index} has an invalid shape")
            stamp, opn, high, low, close, volume = item
            candles.append({
                "timestamp": stamp, "open": opn, "high": high,
                "low": low, "close": close, "volume": volume,
            })
        from aashu_quantum.data.quality import validate_candles
        checked = validate_candles(candles)["candles"] if candles else []
        return {
            "provider": "ANGEL_ONE_SMARTAPI", "exchange": exchange,
            "symboltoken": token, "timeframe": timeframe,
            "data_kind": "AUTHENTICATED_HISTORICAL_OHLCV",
            "live_verified": False, "live_orders_enabled": False,
            "candle_count": len(checked), "candles": checked,
        }


SESSION = AngelOneSmartAPI()
