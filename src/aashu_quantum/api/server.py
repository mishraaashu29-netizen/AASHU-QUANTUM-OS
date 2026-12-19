"""Small standard-library WSGI API for the AASHU dashboard.

The server binds to loopback by default. It accepts user-supplied OHLC candles
for research only; it has no broker, order-placement, or persistence route.
"""
from __future__ import annotations

import json
from pathlib import Path
import os
from collections.abc import Callable, Iterable, Mapping
from wsgiref.simple_server import make_server
from typing import Any
from aashu_quantum.data.catalog import market_catalog
from aashu_quantum.data.quality import validate_candles
from aashu_quantum.orchestration.pipeline import run_research_pipeline
from aashu_quantum.quant.paper_ledger import PaperLedger
from aashu_quantum.risk.gate import PaperOrderRequest, RiskLimits

MAX_BODY_BYTES = 1_000_000
WEB_ROOT = Path(__file__).resolve().parents[3] / "web"
STATIC_FILES = {"/assets/dashboard.css": ("dashboard.css", "text/css; charset=utf-8"),
                "/assets/dashboard.js": ("dashboard.js", "text/javascript; charset=utf-8")}
JSON_HEADERS = [("Content-Type", "application/json; charset=utf-8"),
                ("Cache-Control", "no-store"),
                ("X-Content-Type-Options", "nosniff")]


def _response(start_response: Callable[..., Any], status: str, payload: Mapping[str, Any]) -> list[bytes]:
    body = json.dumps(payload, allow_nan=False, separators=(",", ":")).encode("utf-8")
    start_response(status, JSON_HEADERS + [("Content-Length", str(len(body)))])
    return [body]



def _static_response(start_response: Callable[..., Any], path: Path, content_type: str) -> list[bytes]:
    """Serve only fixed dashboard assets selected by the route allowlist."""
    try:
        body = path.read_bytes()
    except OSError:
        return _response(start_response, "404 Not Found", {"error": "ASSET_NOT_FOUND"})
    start_response("200 OK", [
        ("Content-Type", content_type), ("Content-Length", str(len(body))),
        ("Cache-Control", "no-cache"), ("X-Content-Type-Options", "nosniff"),
        ("Content-Security-Policy", "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"),
    ])
    return [body]


def create_app(ledger_path: str | Path | None = None) -> Callable[..., Iterable[bytes]]:
    """Create a WSGI application with research and local paper-ledger routes."""
    selected_path = ledger_path or os.environ.get("AASHU_PAPER_DB", str(Path.home() / ".aashu_quantum" / "paper_portfolio.sqlite3"))
    ledger = PaperLedger(selected_path)
    def app(environ: Mapping[str, Any], start_response: Callable[..., Any]) -> list[bytes]:
        method = str(environ.get("REQUEST_METHOD", "GET")).upper()
        path = str(environ.get("PATH_INFO", "/"))
        if method == "GET" and path in {"/", "/dashboard", "/dashboard/"}:
            return _static_response(start_response, WEB_ROOT / "index.html", "text/html; charset=utf-8")
        if method == "GET" and path in STATIC_FILES:
            filename, content_type = STATIC_FILES[path]
            return _static_response(start_response, WEB_ROOT / filename, content_type)
        if method == "GET" and path == "/api/v1/health":
            return _response(start_response, "200 OK", {
                "status": "ok", "service": "aashu-quantum-dashboard-api",
                "mode": "PAPER_ONLY", "live_orders_enabled": False,
            })
        if method == "GET" and path == "/api/v1/markets":
            return _response(start_response, "200 OK", market_catalog())
        if method == "GET" and path == "/api/v1/paper/portfolio":
            return _response(start_response, "200 OK", ledger.portfolio())
        if method == "GET" and path == "/api/v1/paper/trades":
            return _response(start_response, "200 OK", {"trades": ledger.journal()})
        if path not in {"/api/v1/research", "/api/v1/paper/orders"}:
            return _response(start_response, "404 Not Found", {"error": "NOT_FOUND"})
        if method != "POST":
            return _response(start_response, "405 Method Not Allowed", {"error": "METHOD_NOT_ALLOWED"})
        content_type = str(environ.get("CONTENT_TYPE", "")).split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            return _response(start_response, "415 Unsupported Media Type", {"error": "JSON_REQUIRED"})
        raw_length = environ.get("CONTENT_LENGTH", "")
        try:
            length = int(raw_length) if raw_length else 0
        except (TypeError, ValueError):
            return _response(start_response, "400 Bad Request", {"error": "INVALID_CONTENT_LENGTH"})
        if length <= 0:
            return _response(start_response, "400 Bad Request", {"error": "EMPTY_BODY"})
        if length > MAX_BODY_BYTES:
            return _response(start_response, "413 Payload Too Large", {"error": "BODY_TOO_LARGE"})
        stream = environ.get("wsgi.input")
        if stream is None:
            return _response(start_response, "400 Bad Request", {"error": "BODY_UNAVAILABLE"})
        try:
            raw = stream.read(length)
            if len(raw) != length:
                raise ValueError("incomplete request body")
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("request body must be a JSON object")
            if path == "/api/v1/paper/orders":
                required = ("idempotency_key", "symbol", "side", "quantity", "reference_price", "stop_price")
                if any(key not in payload for key in required):
                    raise ValueError("missing required paper order field")
                request = PaperOrderRequest(
                    symbol=payload["symbol"], side=payload["side"],
                    quantity=payload["quantity"], reference_price=payload["reference_price"],
                    stop_price=payload["stop_price"],
                )
                result = ledger.submit(request, payload["idempotency_key"], limits=RiskLimits())
                status = "200 OK" if result.get("executed") else "409 Conflict"
                return _response(start_response, status, result)
            candles = payload.get("candles")
            if not isinstance(candles, list):
                raise ValueError("candles must be a JSON array")
            validated = validate_candles(candles)["candles"]
            require_live = payload.get("require_live_verified", False)
            if not isinstance(require_live, bool):
                raise ValueError("require_live_verified must be boolean")
            source = payload.get("source", "client-upload")
            if not isinstance(source, str) or not source.strip() or len(source) > 100:
                raise ValueError("source must be a non-empty string of at most 100 characters")
            report = run_research_pipeline(
                validated,
                source_status={
                    "status": "FRESH_UNVERIFIED",
                    "source": source,
                    "data_kind": "CLIENT_SUPPLIED_UNVERIFIED",
                    "live_verified": False,
                },
                require_live_verified=require_live,
            )
            return _response(start_response, "200 OK", {"ok": True, "report": report})
        except (UnicodeDecodeError, json.JSONDecodeError):
            return _response(start_response, "400 Bad Request", {"error": "INVALID_JSON"})
        except (ValueError, TypeError) as exc:
            return _response(start_response, "400 Bad Request", {"error": "INVALID_REQUEST", "detail": str(exc)})
        except Exception:
            # Keep internal exception details out of client responses.
            return _response(start_response, "500 Internal Server Error", {"error": "INTERNAL_ERROR"})

    return app


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Run the dashboard API; loopback binding prevents LAN exposure by default."""
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("dashboard API must bind to loopback; remote binding is disabled")
    if isinstance(port, bool) or not isinstance(port, int) or not 1024 <= port <= 65535:
        raise ValueError("port must be an integer between 1024 and 65535")
    with make_server(host, port, create_app()) as httpd:
        print(f"AASHU QUANTUM dashboard API listening on http://{host}:{port}")
        print("Paper-only research API. Press Ctrl+C to stop.")
        httpd.serve_forever()


if __name__ == "__main__":
    serve()
