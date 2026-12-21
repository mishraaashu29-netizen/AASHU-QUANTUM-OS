"""Small standard-library WSGI API for the AASHU dashboard; loopback and paper-only."""
from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from collections.abc import Callable, Iterable, Mapping
from wsgiref.simple_server import make_server
from typing import Any
from aashu_quantum.data.catalog import market_catalog
from aashu_quantum.data.quality import validate_candles
from aashu_quantum.data.resample import aggregate_candles
from aashu_quantum.orchestration.pipeline import run_research_pipeline
from aashu_quantum.paper.ledger import PaperLedger
from aashu_quantum.risk.sizing import calculate_position_size
from aashu_quantum.risk.portfolio import assess_portfolio_positions
from aashu_quantum.risk.correlation import analyze_correlation
from aashu_quantum.risk.covariance import assess_portfolio_covariance
from aashu_quantum.agents.multi_timeframe import analyze_multi_timeframe
from aashu_quantum.quant.walk_forward import run_walk_forward, ema_crossover_signal
from aashu_quantum.data.angelone import SESSION, AngelOneError
from aashu_quantum.data.delta_exchange import PUBLIC_DELTA, DeltaExchangeError
from aashu_quantum.data.angelone_stream_client import AngelOneLTPStream
from aashu_quantum.research.angelone_report import analyze_verified_candles
from aashu_quantum.research.multi_timeframe_report import analyze_verified_multi_timeframe
from aashu_quantum.research.crypto_multi_timeframe import run_crypto_multi_timeframe_research
from aashu_quantum.research.crypto_walk_forward import run_crypto_walk_forward

MAX_BODY_BYTES = 1_000_000
ANGELONE_STREAM = AngelOneLTPStream(SESSION.stream_credentials)
WEB_ROOT = Path(__file__).resolve().parents[3] / "web"
STATIC_FILES = {"/assets/dashboard.css": ("dashboard.css", "text/css; charset=utf-8"),
                "/assets/dashboard.js": ("dashboard.js", "text/javascript; charset=utf-8")}
JSON_HEADERS = [("Content-Type", "application/json; charset=utf-8"),
                ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff")]


def _response(start_response: Callable[..., Any], status: str, payload: Mapping[str, Any]) -> list[bytes]:
    body = json.dumps(payload, allow_nan=False, separators=(",", ":")).encode("utf-8")
    start_response(status, JSON_HEADERS + [("Content-Length", str(len(body)))])
    return [body]


def _static_response(start_response: Callable[..., Any], path: Path, content_type: str) -> list[bytes]:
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


def create_app(database_path: str | Path | None = None) -> Callable[..., Iterable[bytes]]:
    ledger = PaperLedger(database_path)

    def app(environ: Mapping[str, Any], start_response: Callable[..., Any]) -> list[bytes]:
        method = str(environ.get("REQUEST_METHOD", "GET")).upper()
        path = str(environ.get("PATH_INFO", "/"))
        if method == "GET" and path in {"/", "/dashboard", "/dashboard/"}:
            return _static_response(start_response, WEB_ROOT / "index.html", "text/html; charset=utf-8")
        if method == "GET" and path in STATIC_FILES:
            filename, content_type = STATIC_FILES[path]
            return _static_response(start_response, WEB_ROOT / filename, content_type)
        if method == "GET" and path == "/api/v1/health":
            return _response(start_response, "200 OK", {"status": "ok", "service": "aashu-quantum-dashboard-api",
                                                        "mode": "PAPER_ONLY", "live_orders_enabled": False})
        if method == "GET" and path == "/api/v1/markets":
            return _response(start_response, "200 OK", market_catalog())
        if method == "GET" and path == "/api/v1/providers/delta/status":
            return _response(start_response, "200 OK", PUBLIC_DELTA.status())
        if method == "GET" and path == "/api/v1/providers/delta/ticker":
            from urllib.parse import parse_qs
            query = parse_qs(str(environ.get("QUERY_STRING", "")))
            try:
                return _response(start_response, "200 OK", PUBLIC_DELTA.ticker((query.get("symbol") or ["BTCUSD"])[0]))
            except DeltaExchangeError as exc:
                return _response(start_response, "400 Bad Request", {"error": str(exc)})
        if method == "GET" and path == "/api/v1/providers/angelone/status":
            return _response(start_response, "200 OK", SESSION.status())
        if method == "GET" and path == "/api/v1/providers/angelone/stream/status":
            return _response(start_response, "200 OK", ANGELONE_STREAM.status())
        if method == "GET" and path == "/api/v1/providers/angelone/stream/latest":
            return _response(start_response, "200 OK", ANGELONE_STREAM.latest())
        if method == "GET" and path == "/api/v1/paper/portfolio":
            return _response(start_response, "200 OK", ledger.snapshot())
        if method == "GET" and path == "/api/v1/paper/portfolio/live-valuation":
            portfolio = ledger.snapshot()
            marks = {}
            sources = {}
            for position in portfolio["positions"]:
                symbol = position["symbol"]
                try:
                    quote = PUBLIC_DELTA.ticker(symbol)
                    if quote.get("live_verified") is True:
                        marks[symbol] = quote["last_price"]
                        sources[symbol] = {
                            "provider": quote["provider"],
                            "data_kind": quote["data_kind"],
                            "live_verified": True,
                        }
                except DeltaExchangeError:
                    sources[symbol] = {
                        "provider": "DELTA_EXCHANGE_INDIA",
                        "data_kind": "UNAVAILABLE",
                        "live_verified": False,
                    }
            valuation = ledger.valuation(marks)
            valuation["provider_by_symbol"] = sources
            all_marks_verified = (
                valuation["complete"]
                and len(sources) == len(portfolio["positions"])
                and all(item.get("live_verified") is True for item in sources.values())
            )
            valuation["live_verified"] = all_marks_verified
            valuation["data_kind"] = (
                "DELTA_LIVE_PUBLIC_TICKER_MARKS" if all_marks_verified
                else "NO_OPEN_POSITIONS" if not portfolio["positions"]
                else "PARTIAL_OR_UNAVAILABLE_MARKS"
            )
            valuation["status"] = (
                "LIVE_MARKS_COMPLETE" if all_marks_verified
                else "NO_OPEN_POSITIONS" if not portfolio["positions"]
                else "PARTIAL_OR_UNAVAILABLE"
            )
            return _response(start_response, "200 OK", valuation)
        if method == "GET" and path == "/api/v1/paper/trades.csv":
            body = ledger.export_trades_csv().encode("utf-8")
            start_response("200 OK", [("Content-Type", "text/csv; charset=utf-8"),
                                      ("Content-Disposition", 'attachment; filename="aashu-paper-trades.csv"'),
                                      ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                                      ("Content-Length", str(len(body)))])
            return [body]
        allowed_post = {"/api/v1/providers/delta/candles", "/api/v1/providers/delta/multi-timeframe-research", "/api/v1/providers/angelone/connect", "/api/v1/providers/angelone/disconnect", "/api/v1/providers/angelone/quote", "/api/v1/providers/angelone/candles", "/api/v1/providers/angelone/research", "/api/v1/providers/angelone/multi-timeframe-research", "/api/v1/providers/angelone/stream/start", "/api/v1/providers/angelone/stream/stop", "/api/v1/research", "/api/v1/data/aggregate", "/api/v1/paper/orders", "/api/v1/paper/kill-switch", "/api/v1/paper/valuation", "/api/v1/risk/position-size", "/api/v1/research/multi-timeframe", "/api/v1/risk/portfolio-assessment", "/api/v1/risk/correlation", "/api/v1/risk/delta-correlation", "/api/v1/risk/delta-covariance", "/api/v1/risk/covariance", "/api/v1/backtest/walk-forward", "/api/v1/backtest/crypto-walk-forward"}
        if path not in allowed_post:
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
            if path == "/api/v1/providers/delta/multi-timeframe-research":
                try:
                    symbol = payload.get("symbol", "BTCUSD")
                    limit = payload.get("limit", 500)
                    if isinstance(limit, bool) or not isinstance(limit, int) or not 60 <= limit <= 500:
                        raise ValueError("limit must be an integer between 60 and 500")
                    report = run_crypto_multi_timeframe_research(symbol, provider=PUBLIC_DELTA, limit=limit)
                    return _response(start_response, "200 OK", report)
                except (DeltaExchangeError, ValueError) as exc:
                    return _response(start_response, "400 Bad Request", {"error": str(exc)})
            if path == "/api/v1/providers/delta/candles":
                try:
                    market = PUBLIC_DELTA.candles(
                        symbol=payload.get("symbol", "BTCUSD"),
                        resolution=payload.get("resolution", "5m"),
                        start=payload.get("start"), end=payload.get("end"),
                        limit=payload.get("limit", 200),
                    )
                    return _response(start_response, "200 OK", market)
                except DeltaExchangeError as exc:
                    return _response(start_response, "400 Bad Request", {"error": str(exc)})
            if path == "/api/v1/providers/angelone/connect":
                return _response(start_response, "200 OK", SESSION.connect(payload))
            if path == "/api/v1/providers/angelone/disconnect":
                ANGELONE_STREAM.stop()
                return _response(start_response, "200 OK", SESSION.disconnect())
            if path == "/api/v1/providers/angelone/quote":
                return _response(start_response, "200 OK", SESSION.quote(payload))
            if path == "/api/v1/providers/angelone/candles":
                return _response(start_response, "200 OK", SESSION.historical_candles(payload))
            if path == "/api/v1/providers/angelone/research":
                market = SESSION.historical_candles(payload)
                report = analyze_verified_candles(market["candles"], timeframe=market["timeframe"])
                report["market_data"] = {key: market[key] for key in (
                    "provider", "exchange", "symboltoken", "timeframe",
                    "data_kind", "live_verified", "candle_count"
                )}
                return _response(start_response, "200 OK", report)
            if path == "/api/v1/providers/angelone/multi-timeframe-research":
                exchange = payload.get("exchange")
                token = payload.get("symboltoken")
                if not isinstance(exchange, str) or not isinstance(token, str):
                    raise ValueError("exchange and numeric symboltoken are required")
                now = datetime.now(ZoneInfo("Asia/Kolkata"))
                windows = {"5m": 5, "15m": 20, "1h": 60}
                frames = {}
                provenance = {}
                for timeframe, days in windows.items():
                    end = now
                    start = now - timedelta(days=days)
                    try:
                        market = SESSION.historical_candles({
                            "exchange": exchange, "symboltoken": token,
                            "timeframe": timeframe,
                            "fromdate": start.strftime("%Y-%m-%d %H:%M"),
                            "todate": end.strftime("%Y-%m-%d %H:%M"),
                        })
                    except AngelOneError:
                        frames[timeframe] = []
                        provenance[timeframe] = {
                            "provider": "ANGEL_ONE_SMARTAPI",
                            "data_kind": "UNAVAILABLE",
                            "live_verified": False,
                            "candle_count": 0,
                        }
                        continue
                    frames[timeframe] = market["candles"]
                    provenance[timeframe] = {
                        "provider": market["provider"],
                        "data_kind": market["data_kind"],
                        "live_verified": market["live_verified"],
                        "candle_count": market["candle_count"],
                    }
                report = analyze_verified_multi_timeframe(frames)
                report["market_data"] = {
                    "exchange": exchange, "symboltoken": token,
                    "source_by_timeframe": provenance,
                }
                return _response(start_response, "200 OK", report)
            if path == "/api/v1/providers/angelone/stream/start":
                SESSION.stream_credentials()
                return _response(start_response, "200 OK", ANGELONE_STREAM.start(payload.get("subscriptions")))
            if path == "/api/v1/providers/angelone/stream/stop":
                return _response(start_response, "200 OK", ANGELONE_STREAM.stop())
            if path == "/api/v1/data/aggregate":
                candles = payload.get("candles")
                interval = payload.get("interval_seconds")
                if not isinstance(candles, list):
                    raise ValueError("candles must be a JSON array")
                return _response(start_response, "200 OK", aggregate_candles(candles, interval))
            if path == "/api/v1/paper/kill-switch":
                enabled = payload.get("enabled")
                if not isinstance(enabled, bool):
                    raise ValueError("enabled must be boolean")
                return _response(start_response, "200 OK", ledger.set_kill_switch(enabled))
            if path == "/api/v1/risk/correlation":
                prices = payload.get("prices")
                if not isinstance(prices, dict):
                    raise ValueError("prices must map each symbol to an aligned close-price array")
                return _response(start_response, "200 OK", analyze_correlation(
                    prices, windows=payload.get("windows", [7, 14, 30, 60, 90]),
                    periods_per_day=payload.get("periods_per_day", 1),
                ))
            if path == "/api/v1/risk/covariance":
                prices, weights = payload.get("prices"), payload.get("weights")
                if not isinstance(prices, dict) or not isinstance(weights, dict):
                    raise ValueError("prices and weights must be objects keyed by the same symbols")
                return _response(start_response, "200 OK", assess_portfolio_covariance(prices, weights))
            if path == "/api/v1/risk/delta-correlation":
                symbols = payload.get("symbols")
                if not isinstance(symbols, list) or not 2 <= len(symbols) <= 10:
                    raise ValueError("symbols must contain between 2 and 10 Delta product symbols")
                normalized = []
                for symbol in symbols:
                    if not isinstance(symbol, str):
                        raise ValueError("each symbol must be a string")
                    item = symbol.strip().upper()
                    if not item or item in normalized:
                        raise ValueError("symbols must be non-empty and unique")
                    normalized.append(item)
                resolution = payload.get("resolution", "1d")
                if resolution != "1d":
                    raise ValueError("Delta correlation currently requires 1d candles for reliable 7-90 day windows")
                limit = payload.get("limit", 100)
                if isinstance(limit, bool) or not isinstance(limit, int) or not 91 <= limit <= 500:
                    raise ValueError("limit must be between 91 and 500 daily candles")
                end = payload.get("end")
                if end is None:
                    end = int(datetime.now(ZoneInfo("UTC")).timestamp())
                start = payload.get("start")
                if start is None:
                    start = end - 90 * 24 * 60 * 60
                if isinstance(start, bool) or not isinstance(start, int) or isinstance(end, bool) or not isinstance(end, int):
                    raise ValueError("start and end must be Unix timestamps in seconds")
                if start <= 0 or end <= start or end - start > 90 * 24 * 60 * 60:
                    raise ValueError("Delta correlation time range must be positive and no longer than 90 days")
                timestamp_maps = {}
                for symbol in normalized:
                    market = PUBLIC_DELTA.candles(symbol=symbol, resolution=resolution,
                                                  start=start, end=end, limit=limit)
                    rows = market.get("candles", []) if isinstance(market, dict) else []
                    if not isinstance(rows, list):
                        rows = []
                    clean_rows = {}
                    for candle in rows:
                        if not isinstance(candle, dict):
                            continue
                        try:
                            stamp = candle.get("timestamp")
                            close = candle.get("close")
                            if isinstance(stamp, bool) or isinstance(close, bool):
                                continue
                            stamp, close = int(stamp), float(close)
                            if stamp > 0 and close > 0 and close < float("inf"):
                                clean_rows[stamp] = close
                        except (TypeError, ValueError, OverflowError):
                            continue
                    timestamp_maps[symbol] = clean_rows
                common = sorted(set.intersection(*(set(values) for values in timestamp_maps.values())))
                if len(common) < 3:
                    return _response(start_response, "200 OK", {
                        "status": "INSUFFICIENT_ALIGNED_HISTORY", "symbols": normalized,
                        "aligned_candles": len(common), "required_minimum": 3,
                        "data_kind": "DELTA_PUBLIC_HISTORICAL_CANDLES",
                        "live_verified": False, "live_orders_enabled": False,
                        "warning": "Symbols do not have enough common daily candle timestamps; no correlation was fabricated.",
                    })
                prices = {symbol: [timestamp_maps[symbol][stamp] for stamp in common]
                          for symbol in normalized}
                analysis = analyze_correlation(
                    prices, windows=payload.get("windows", [7, 14, 30, 60, 90]),
                    periods_per_day=1,
                )
                analysis.update({
                    "status": "OK", "provider": "DELTA_EXCHANGE_INDIA",
                    "resolution": resolution, "aligned_candles": len(common),
                    "first_aligned_timestamp": common[0], "last_aligned_timestamp": common[-1],
                    "data_kind": "DELTA_PUBLIC_ALIGNED_DAILY_CLOSES",
                    "live_verified": False, "live_orders_enabled": False,
                    "warning": "Historical daily correlation only. It is not a trade signal or guaranteed hedge; live orders remain disabled.",
                })
                return _response(start_response, "200 OK", analysis)
            if path == "/api/v1/risk/delta-covariance":
                symbols = payload.get("symbols")
                weights = payload.get("weights")
                if not isinstance(symbols, list) or not 2 <= len(symbols) <= 10:
                    raise ValueError("symbols must contain between 2 and 10 Delta product symbols")
                if not isinstance(weights, dict):
                    raise ValueError("weights must be an object keyed by symbol")
                normalized = []
                for symbol in symbols:
                    if not isinstance(symbol, str):
                        raise ValueError("each symbol must be a string")
                    item = symbol.strip().upper()
                    if not item or item in normalized:
                        raise ValueError("symbols must be non-empty and unique")
                    normalized.append(item)
                if set(weights) != set(normalized):
                    raise ValueError("weights must contain exactly the requested symbols")
                limit = payload.get("limit", 100)
                if isinstance(limit, bool) or not isinstance(limit, int) or not 91 <= limit <= 500:
                    raise ValueError("limit must be between 91 and 500 daily candles")
                end = payload.get("end")
                if end is None:
                    end = int(datetime.now(ZoneInfo("UTC")).timestamp())
                start = payload.get("start")
                if start is None:
                    start = end - 90 * 24 * 60 * 60
                if isinstance(start, bool) or not isinstance(start, int) or isinstance(end, bool) or not isinstance(end, int):
                    raise ValueError("start and end must be Unix timestamps in seconds")
                if start <= 0 or end <= start or end - start > 90 * 24 * 60 * 60:
                    raise ValueError("Delta covariance time range must be positive and no longer than 90 days")
                timestamp_maps = {}
                for symbol in normalized:
                    market = PUBLIC_DELTA.candles(symbol=symbol, resolution="1d",
                                                  start=start, end=end, limit=limit)
                    rows = market.get("candles", []) if isinstance(market, dict) else []
                    clean_rows = {}
                    if isinstance(rows, list):
                        for candle in rows:
                            if not isinstance(candle, dict):
                                continue
                            try:
                                stamp, close = candle.get("timestamp"), candle.get("close")
                                if isinstance(stamp, bool) or isinstance(close, bool):
                                    continue
                                stamp, close = int(stamp), float(close)
                                if stamp > 0 and close > 0 and close < float("inf"):
                                    clean_rows[stamp] = close
                            except (TypeError, ValueError, OverflowError):
                                continue
                    timestamp_maps[symbol] = clean_rows
                common = sorted(set.intersection(*(set(values) for values in timestamp_maps.values())))
                if len(common) < 3:
                    return _response(start_response, "200 OK", {
                        "status": "INSUFFICIENT_ALIGNED_HISTORY", "symbols": normalized,
                        "aligned_candles": len(common), "required_minimum": 3,
                        "data_kind": "DELTA_PUBLIC_HISTORICAL_CANDLES",
                        "live_verified": False, "live_orders_enabled": False,
                        "warning": "Insufficient common timestamps; portfolio covariance not calculated.",
                    })
                prices = {symbol: [timestamp_maps[symbol][stamp] for stamp in common]
                          for symbol in normalized}
                result = assess_portfolio_covariance(prices, weights)
                result.update({
                    "provider": "DELTA_EXCHANGE_INDIA", "resolution": "1d",
                    "aligned_candles": len(common),
                    "first_aligned_timestamp": common[0], "last_aligned_timestamp": common[-1],
                    "data_kind": "DELTA_PUBLIC_ALIGNED_DAILY_CLOSES",
                })
                return _response(start_response, "200 OK", result)
            if path == "/api/v1/risk/portfolio-assessment":
                positions = payload.get("positions")
                if not isinstance(positions, list):
                    raise ValueError("positions must be an array")
                return _response(start_response, "200 OK", assess_portfolio_positions(
                    equity=payload.get("equity"), positions=positions,
                    max_gross_exposure_fraction=payload.get("max_gross_exposure_fraction", 1.0),
                    max_single_position_fraction=payload.get("max_single_position_fraction", 0.25),
                    max_total_stop_risk_fraction=payload.get("max_total_stop_risk_fraction", 0.02),
                ))
            if path == "/api/v1/risk/position-size":
                required = ("equity", "entry_price", "stop_price", "side")
                if any(key not in payload for key in required):
                    raise ValueError("equity, entry_price, stop_price and side are required")
                result = calculate_position_size(
                    equity=payload["equity"],
                    entry_price=payload["entry_price"],
                    stop_price=payload["stop_price"],
                    side=payload["side"],
                    risk_fraction=payload.get("risk_fraction", 0.01),
                    max_notional=payload.get("max_notional", 10_000.0),
                    quantity_step=payload.get("quantity_step", 1.0),
                )
                return _response(start_response, "200 OK" if result["approved"] else "400 Bad Request", result)
            if path == "/api/v1/backtest/crypto-walk-forward":
                candles = payload.get("candles")
                if not isinstance(candles, list):
                    raise ValueError("candles must be an array")
                result = run_crypto_walk_forward(
                    payload.get("symbol", "BTCUSD"), candles,
                    timeframe=payload.get("timeframe", "5m"),
                    train_size=payload.get("train_size", 60),
                    test_size=payload.get("test_size", 20),
                    step_size=payload.get("step_size"),
                    initial_cash=payload.get("initial_cash", 100_000.0),
                    fee_rate=payload.get("fee_rate", 0.0005),
                    slippage_rate=payload.get("slippage_rate", 0.0005),
                )
                return _response(start_response, "200 OK", result)
            if path == "/api/v1/backtest/walk-forward":
                candles = payload.get("candles")
                if not isinstance(candles, list):
                    raise ValueError("candles must be an array")
                strategy_name = payload.get("strategy", "ema_crossover")
                if strategy_name != "ema_crossover":
                    raise ValueError("only ema_crossover strategy is currently supported")
                fast_period = payload.get("fast_period", 20)
                slow_period = payload.get("slow_period", 50)
                strategy = lambda history: ema_crossover_signal(
                    history, fast_period=fast_period, slow_period=slow_period
                )
                result = run_walk_forward(
                    candles, strategy,
                    train_size=payload.get("train_size", 60),
                    test_size=payload.get("test_size", 20),
                    step_size=payload.get("step_size"),
                    initial_cash=payload.get("initial_cash", 100_000.0),
                    fee_rate=payload.get("fee_rate", 0.0005),
                    slippage_rate=payload.get("slippage_rate", 0.0005),
                )
                return _response(start_response, "200 OK", result)
            if path == "/api/v1/research/multi-timeframe":
                frames = payload.get("frames")
                if not isinstance(frames, dict):
                    raise ValueError("frames must be an object mapping timeframe names to candle arrays")
                return _response(start_response, "200 OK", analyze_multi_timeframe(frames))
            if path == "/api/v1/paper/valuation":
                prices = payload.get("prices")
                if not isinstance(prices, dict):
                    raise ValueError("prices must be a JSON object mapping symbols to positive mark prices")
                return _response(start_response, "200 OK", ledger.valuation(prices))
            if path == "/api/v1/paper/orders":
                result = ledger.execute(payload)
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
            report = run_research_pipeline(validated, source_status={
                "status": "FRESH_UNVERIFIED", "source": source,
                "data_kind": "CLIENT_SUPPLIED_UNVERIFIED", "live_verified": False,
            }, require_live_verified=require_live)
            return _response(start_response, "200 OK", {"ok": True, "report": report})
        except (UnicodeDecodeError, json.JSONDecodeError):
            return _response(start_response, "400 Bad Request", {"error": "INVALID_JSON"})
        except AngelOneError as exc:
            return _response(start_response, "400 Bad Request", {"error": "ANGELONE_REQUEST_FAILED", "detail": str(exc)})
        except (ValueError, TypeError) as exc:
            return _response(start_response, "400 Bad Request", {"error": "INVALID_REQUEST", "detail": str(exc)})
        except Exception:
            return _response(start_response, "500 Internal Server Error", {"error": "INTERNAL_ERROR"})
    return app


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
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
