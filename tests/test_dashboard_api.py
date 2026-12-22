import io
import json

from aashu_quantum.api.server import MAX_BODY_BYTES, create_app


def call_app(method="GET", path="/api/v1/health", payload=None, content_type="application/json", length_override=None):
    body = b"" if payload is None else json.dumps(payload).encode()
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "CONTENT_TYPE": content_type,
        "CONTENT_LENGTH": str(len(body)) if length_override is None else str(length_override),
        "wsgi.input": io.BytesIO(body),
    }
    captured = {}
    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = dict(headers)
    result = b"".join(create_app(':memory:')(environ, start_response))
    return captured["status"], json.loads(result)


def candles(n=60):
    rows = []
    for i in range(n):
        close = 100 + i * 0.2
        day = 1 + i // 24
        hour = i % 24
        rows.append({
            "timestamp": f"2026-01-{day:02d}T{hour:02d}:00:00+00:00",
            "open": close - 0.1, "high": close + 0.3,
            "low": close - 0.3, "close": close, "volume": 10,
        })
    return rows


def test_health_is_paper_only():
    status, body = call_app()
    assert status == "200 OK"
    assert body["status"] == "ok"
    assert body["live_orders_enabled"] is False


def test_market_catalog_does_not_claim_live_feeds():
    status, body = call_app(path="/api/v1/markets")
    assert status == "200 OK"
    assert body["live_data_available"] is False
    assert body["providers"] == []


def test_research_returns_council_report_without_order():
    status, body = call_app("POST", "/api/v1/research", {"candles": candles()})
    assert status == "200 OK"
    assert body["ok"] is True
    assert body["report"]["research"]["mode"] == "RESEARCH_ONLY"
    assert len(body["report"]["research"]["smc_history"]) == len(candles())
    assert body["report"]["research"]["smc_history"][-1]["index"] == len(candles()) - 1
    assert body["report"]["data"]["live_verified"] is False
    assert body["report"]["live_orders_enabled"] is False
    assert body["report"]["paper_order_created"] is False


def test_research_can_fail_closed_when_live_verification_is_required():
    status, body = call_app("POST", "/api/v1/research", {
        "candles": candles(), "require_live_verified": True,
    })
    assert status == "200 OK"
    assert body["report"]["pipeline_status"] == "BLOCKED"
    assert body["report"]["blocked_reason"] == "LIVE_VERIFICATION_REQUIRED"


def test_invalid_candles_return_client_error():
    status, body = call_app("POST", "/api/v1/research", {"candles": [{"close": 1}]})
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"


def test_non_json_request_is_rejected():
    status, body = call_app("POST", "/api/v1/research", {"candles": candles()}, "text/plain")
    assert status == "415 Unsupported Media Type"
    assert body["error"] == "JSON_REQUIRED"


def test_unknown_route_and_wrong_method_are_rejected():
    assert call_app(path="/missing")[0] == "404 Not Found"
    assert call_app("GET", "/api/v1/research")[0] == "405 Method Not Allowed"


def test_oversized_content_length_is_rejected_before_reading():
    status, body = call_app("POST", "/api/v1/research", {"candles": []},
                            length_override=MAX_BODY_BYTES + 1)
    assert status == "413 Payload Too Large"
    assert body["error"] == "BODY_TOO_LARGE"



def test_dashboard_home_and_assets_are_served():
    def request(path):
        captured = {}
        def start_response(status, headers):
            captured["status"] = status
            captured["headers"] = dict(headers)
        body = b"".join(create_app()({
            "REQUEST_METHOD": "GET", "PATH_INFO": path,
            "wsgi.input": io.BytesIO(), "CONTENT_LENGTH": "0",
        }, start_response))
        return captured, body

    home, html = request("/dashboard")
    css, stylesheet = request("/assets/dashboard.css")
    js, script = request("/assets/dashboard.js")
    assert home["status"] == "200 OK"
    assert b"AASHU" in html
    assert home["headers"]["Content-Security-Policy"].startswith("default-src 'self'")
    assert css["status"] == "200 OK" and b".workspace" in stylesheet
    assert js["status"] == "200 OK" and b"/api/v1/research" in script
    assert request("/assets/../../pyproject.toml")[0]["status"] == "404 Not Found"



def test_paper_portfolio_starts_with_virtual_cash(tmp_path):
    app = create_app(tmp_path / "paper.sqlite3")
    captured = {}
    def start_response(status, headers):
        captured["status"] = status
    body = b"".join(app({
        "REQUEST_METHOD": "GET", "PATH_INFO": "/api/v1/paper/portfolio",
        "wsgi.input": io.BytesIO(), "CONTENT_LENGTH": "0",
    }, start_response))
    result = json.loads(body)
    assert captured["status"] == "200 OK"
    assert result["cash"] == 100000.0
    assert result["positions"] == []
    assert result["live_orders_enabled"] is False


def test_paper_order_endpoint_persists_and_rejects_duplicate(tmp_path):
    app = create_app(tmp_path / "paper.sqlite3")
    payload = {"request_id": "api-order-1", "symbol": "DEMO", "side": "BUY",
               "quantity": 2, "reference_price": 100, "stop_price": 99}
    def request():
        body = json.dumps(payload).encode()
        captured = {}
        def start_response(status, headers):
            captured["status"] = status
        response = b"".join(app({
            "REQUEST_METHOD": "POST", "PATH_INFO": "/api/v1/paper/orders",
            "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(body)),
            "wsgi.input": io.BytesIO(body),
        }, start_response))
        return captured["status"], json.loads(response)
    status, result = request()
    assert status == "200 OK" and result["executed"] is True
    status, duplicate = request()
    assert status == "409 Conflict"
    assert duplicate["reason"] == "DUPLICATE_REQUEST_ID"


def test_paper_kill_switch_endpoint_blocks_and_reenables_orders(tmp_path):
    app = create_app(tmp_path / "paper.sqlite3")
    def request(payload):
        body = json.dumps(payload).encode()
        captured = {}
        def start_response(status, headers):
            captured["status"] = status
        response = b"".join(app({
            "REQUEST_METHOD": "POST", "PATH_INFO": "/api/v1/paper/kill-switch",
            "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(body)),
            "wsgi.input": io.BytesIO(body),
        }, start_response))
        return captured["status"], json.loads(response)
    status, result = request({"enabled": True})
    assert status == "200 OK" and result["kill_switch"] is True
    status, invalid = request({"enabled": "yes"})
    assert status == "400 Bad Request"
    assert invalid["error"] == "INVALID_REQUEST"


def test_paper_trade_csv_export_route(tmp_path):
    app = create_app(tmp_path / "paper.sqlite3")
    payload = {"request_id": "csv-api-1", "symbol": "DEMO", "side": "BUY",
               "quantity": 1, "reference_price": 100, "stop_price": 99}
    body = json.dumps(payload).encode()
    app({
        "REQUEST_METHOD": "POST", "PATH_INFO": "/api/v1/paper/orders",
        "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
    }, lambda status, headers: None)
    captured = {}
    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = dict(headers)
    output = b"".join(app({
        "REQUEST_METHOD": "GET", "PATH_INFO": "/api/v1/paper/trades.csv",
        "wsgi.input": io.BytesIO(), "CONTENT_LENGTH": "0",
    }, start_response)).decode()
    assert captured["status"] == "200 OK"
    assert "text/csv" in captured["headers"]["Content-Type"]
    assert "csv-api-1,DEMO,BUY" in output


def test_paper_valuation_api_marks_are_unverified_and_not_persisted(tmp_path):
    app = create_app(tmp_path / "paper.sqlite3")
    order_payload = {"request_id": "valuation-buy", "symbol": "DEMO", "side": "BUY",
                     "quantity": 1, "reference_price": 100, "stop_price": 99}
    def post(path, payload):
        body = json.dumps(payload).encode()
        captured = {}
        def start_response(status, headers):
            captured["status"] = status
        response = b"".join(app({
            "REQUEST_METHOD": "POST", "PATH_INFO": path, "CONTENT_TYPE": "application/json",
            "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body),
        }, start_response))
        return captured["status"], json.loads(response)
    assert post("/api/v1/paper/orders", order_payload)[1]["executed"]
    status, valuation = post("/api/v1/paper/valuation", {"prices": {"DEMO": 110}})
    assert status == "200 OK"
    assert valuation["live_verified"] is False
    assert valuation["data_kind"] == "USER_SUPPLIED_UNVERIFIED_MARKS"
    assert valuation["equity"] is not None
    assert post("/api/v1/paper/valuation", {"prices": {"DEMO": -1}})[0] == "400 Bad Request"


def test_timeframe_aggregation_api_returns_only_complete_unverified_bars():
    source = []
    for index in range(10):
        source.append({
            "timestamp": f"2026-12-19T09:{15 + index:02d}:00+00:00",
            "open": 100 + index, "high": 103 + index,
            "low": 98 + index, "close": 102 + index, "volume": 5,
        })
    status, body = call_app("POST", "/api/v1/data/aggregate", {
        "candles": source, "interval_seconds": 300,
    })
    assert status == "200 OK"
    assert body["status"] == "AGGREGATED_UNVERIFIED"
    assert body["live_verified"] is False
    assert body["output_count"] == 2
    assert body["candles"][0]["timestamp"] == "2026-12-19T09:15:00Z"
    assert body["candles"][0]["volume"] == 25.0


def test_timeframe_aggregation_api_rejects_unsupported_interval():
    status, body = call_app("POST", "/api/v1/data/aggregate", {
        "candles": candles(60), "interval_seconds": 120,
    })
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"


def test_position_sizing_api_returns_bounded_paper_calculation():
    status, body = call_app("POST", "/api/v1/risk/position-size", {
        "equity": 10_000, "entry_price": 100, "stop_price": 98,
        "side": "BUY", "risk_fraction": 0.01, "max_notional": 10_000,
    })
    assert status == "200 OK"
    assert body["approved"] is True
    assert body["quantity"] == 50
    assert body["estimated_risk"] == 100
    assert body["live_verified"] is False
    assert body["live_order_created"] is False


def test_position_sizing_api_rejects_invalid_stop():
    status, body = call_app("POST", "/api/v1/risk/position-size", {
        "equity": 100_000, "entry_price": 100, "stop_price": 101, "side": "BUY",
    })
    assert status == "400 Bad Request"
    assert body["reason"] == "BUY_STOP_MUST_BE_BELOW_ENTRY"


def test_position_sizing_api_requires_core_fields():
    status, body = call_app("POST", "/api/v1/risk/position-size", {"equity": 100_000})
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"


def test_multi_timeframe_research_api_returns_unverified_alignment_without_orders():
    frames = {"1m": candles(), "15m": candles()}
    status, body = call_app("POST", "/api/v1/research/multi-timeframe", {"frames": frames})
    assert status == "200 OK"
    assert body["alignment"] == "NO_DIRECTION"
    assert body["decision"] == "WAIT"
    assert set(body["timeframes"]) == {"1m", "15m"}
    assert body["live_verified"] is False
    assert body["live_orders_enabled"] is False
    assert body["paper_order_created"] is False


def test_multi_timeframe_research_api_rejects_missing_or_unknown_frames():
    status, body = call_app("POST", "/api/v1/research/multi-timeframe", {"frames": {"1m": candles()}})
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"
    status, body = call_app("POST", "/api/v1/research/multi-timeframe", {
        "frames": {"2m": candles(), "5m": candles()},
    })
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"


def test_portfolio_risk_assessment_api_returns_aggregate_risk_without_orders():
    status, body = call_app("POST", "/api/v1/risk/portfolio-assessment", {
        "equity": 10000,
        "positions": [
            {"symbol": "AAA", "quantity": 10, "mark_price": 100, "stop_price": 95},
            {"symbol": "BBB", "quantity": 5, "mark_price": 100, "stop_price": 90},
        ],
    })
    assert status == "200 OK"
    assert body["status"] == "WITHIN_LIMITS"
    assert body["gross_exposure"] == 1500
    assert body["total_estimated_stop_risk"] == 100
    assert body["live_verified"] is False
    assert body["orders_created"] is False


def test_portfolio_risk_assessment_api_rejects_invalid_positions():
    status, body = call_app("POST", "/api/v1/risk/portfolio-assessment", {
        "equity": 10000, "positions": [
            {"symbol": "AAA", "quantity": 1, "mark_price": 100, "stop_price": 100},
        ],
    })
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"



def test_walk_forward_backtest_api_reports_out_of_sample_folds_without_orders():
    status, body = call_app("POST", "/api/v1/backtest/walk-forward", {
        "candles": candles(120),
        "strategy": "ema_crossover",
        "train_size": 60,
        "test_size": 20,
        "fast_period": 10,
        "slow_period": 30,
    })
    assert status == "200 OK"
    assert body["mode"] == "WALK_FORWARD_BACKTEST_ONLY"
    assert body["fold_count"] == 3
    assert body["data_kind"] == "USER_SUPPLIED_UNVERIFIED_CANDLES"
    assert body["live_verified"] is False
    assert body["live_orders_enabled"] is False
    assert body["orders_created"] is False


def test_walk_forward_backtest_api_rejects_unknown_strategy_and_bad_windows():
    status, body = call_app("POST", "/api/v1/backtest/walk-forward", {
        "candles": candles(120), "strategy": "magic_profit",
        "train_size": 60, "test_size": 20,
    })
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"
    status, body = call_app("POST", "/api/v1/backtest/walk-forward", {
        "candles": candles(120), "train_size": 0, "test_size": 20,
    })
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"


def test_delta_correlation_aligns_real_provider_timestamps(monkeypatch):
    from aashu_quantum.api import server

    class FakeDelta:
        def candles(self, symbol, resolution, start, end, limit):
            assert resolution == "1d"
            rows = []
            offset = 0 if symbol == "BTCUSD" else 0
            for index in range(91):
                rows.append({"timestamp": 1_700_000_000 + index * 86400,
                             "close": 100.0 + index * (1 if symbol == "BTCUSD" else 2)})
            return {"candles": rows, "live_verified": True}

    monkeypatch.setattr(server, "PUBLIC_DELTA", FakeDelta())
    status, body = call_app("POST", "/api/v1/risk/delta-correlation",
                            {"symbols": ["BTCUSD", "ETHUSD"], "windows": [7, 14, 30, 60, 90]})
    assert status == "200 OK"
    assert body["provider"] == "DELTA_EXCHANGE_INDIA"
    assert body["aligned_candles"] == 91
    assert body["windows"]["90"]["status"] == "OK"
    assert body["data_kind"] == "DELTA_PUBLIC_ALIGNED_DAILY_CLOSES"
    assert body["live_orders_enabled"] is False


def test_delta_correlation_fails_closed_when_timestamps_do_not_overlap(monkeypatch):
    from aashu_quantum.api import server

    class DisjointDelta:
        def candles(self, symbol, resolution, start, end, limit):
            base = 1_700_000_000 if symbol == "BTCUSD" else 1_800_000_000
            return {"candles": [{"timestamp": base + i * 86400, "close": 100.0 + i}
                                for i in range(10)]}

    monkeypatch.setattr(server, "PUBLIC_DELTA", DisjointDelta())
    status, body = call_app("POST", "/api/v1/risk/delta-correlation",
                            {"symbols": ["BTCUSD", "ETHUSD"], "windows": [7]})
    assert status == "200 OK"
    assert body["status"] == "INSUFFICIENT_ALIGNED_HISTORY"
    assert body["aligned_candles"] == 0
    assert body["live_orders_enabled"] is False


def test_delta_correlation_rejects_too_many_symbols():
    status, body = call_app("POST", "/api/v1/risk/delta-correlation",
                            {"symbols": ["BTCUSD"] * 11})
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"


def test_delta_correlation_skips_malformed_provider_rows_and_marks_history_not_live(monkeypatch):
    from aashu_quantum.api import server

    class MalformedDelta:
        def candles(self, symbol, resolution, start, end, limit):
            return {"candles": [
                {"timestamp": 1_700_000_000, "close": 100.0},
                {"timestamp": "bad-time", "close": 101.0},
                {"timestamp": 1_700_086_400, "close": float("nan")},
                None,
            ]}

    monkeypatch.setattr(server, "PUBLIC_DELTA", MalformedDelta())
    status, body = call_app("POST", "/api/v1/risk/delta-correlation",
                            {"symbols": ["BTCUSD", "ETHUSD"], "windows": [7]})
    assert status == "200 OK"
    assert body["status"] == "INSUFFICIENT_ALIGNED_HISTORY"
    assert body["aligned_candles"] == 1
    assert body["live_verified"] is False
    assert body["live_orders_enabled"] is False


def test_portfolio_covariance_api_returns_research_only_metrics():
    status, body = call_app("POST", "/api/v1/risk/covariance", {
        "prices": {"AAA": [100, 110, 99, 108.9], "BBB": [100, 90, 99, 89.1]},
        "weights": {"AAA": 0.5, "BBB": 0.5},
    })
    assert status == "200 OK"
    assert body["status"] == "OK"
    assert body["gross_weight_fraction"] == 1.0
    assert body["correlation"]["AAA"]["BBB"] == -1.0
    assert body["live_verified"] is False
    assert body["live_orders_enabled"] is False


def test_portfolio_covariance_api_rejects_incomplete_weights():
    status, body = call_app("POST", "/api/v1/risk/covariance", {
        "prices": {"AAA": [100, 101, 102], "BBB": [100, 99, 98]},
        "weights": {"AAA": 0.5},
    })
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"


def test_delta_covariance_aligns_provider_closes_and_calculates_weighted_risk(monkeypatch):
    from aashu_quantum.api import server

    class FakeDelta:
        def candles(self, symbol, resolution, start, end, limit):
            values = [100.0, 110.0, 99.0, 108.9] if symbol == "AAA" else [100.0, 90.0, 99.0, 89.1]
            return {"candles": [
                {"timestamp": 1_700_000_000 + i * 86400, "close": value}
                for i, value in enumerate(values)
            ]}

    monkeypatch.setattr(server, "PUBLIC_DELTA", FakeDelta())
    status, body = call_app("POST", "/api/v1/risk/delta-covariance", {
        "symbols": ["AAA", "BBB"], "weights": {"AAA": 0.5, "BBB": 0.5}
    })
    assert status == "200 OK"
    assert body["status"] == "OK"
    assert body["aligned_candles"] == 4
    assert body["correlation"]["AAA"]["BBB"] == -1.0
    assert body["live_verified"] is False
    assert body["live_orders_enabled"] is False


def test_delta_covariance_rejects_weight_symbol_mismatch():
    status, body = call_app("POST", "/api/v1/risk/delta-covariance", {
        "symbols": ["AAA", "BBB"], "weights": {"AAA": 1.0}
    })
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"


def test_delta_covariance_returns_insufficient_when_no_common_candles(monkeypatch):
    from aashu_quantum.api import server

    class NoOverlapDelta:
        def candles(self, symbol, resolution, start, end, limit):
            offset = 0 if symbol == "AAA" else 1000
            return {"candles": [
                {"timestamp": 1_700_000_000 + offset + i * 86400, "close": 100.0 + i}
                for i in range(4)
            ]}

    monkeypatch.setattr(server, "PUBLIC_DELTA", NoOverlapDelta())
    status, body = call_app("POST", "/api/v1/risk/delta-covariance", {
        "symbols": ["AAA", "BBB"], "weights": {"AAA": 0.5, "BBB": 0.5}
    })
    assert status == "200 OK"
    assert body["status"] == "INSUFFICIENT_ALIGNED_HISTORY"
    assert body["aligned_candles"] == 0



def test_crypto_walk_forward_api_uses_symbol_specific_profile_without_orders():
    payload = {
        "candles": candles(120),
        "symbol": "BTCUSD",
        "timeframe": "5m",
        "train_size": 60,
        "test_size": 20,
        "fee_rate": 0.001,
        "slippage_rate": 0.001,
    }
    status, body = call_app("POST", "/api/v1/backtest/crypto-walk-forward", payload)
    assert status == "200 OK"
    assert body["symbol"] == "BTCUSD"
    assert body["timeframe"] == "5m"
    assert body["fold_count"] == 3
    assert body["total_fees"] >= 0
    assert body["live_verified"] is False
    assert body["live_orders_enabled"] is False
    assert body["paper_orders_created"] is False


def test_crypto_walk_forward_api_rejects_short_history_and_unknown_timeframe():
    base = {"candles": candles(120), "symbol": "BTCUSD", "timeframe": "5m",
            "train_size": 56, "test_size": 20}
    status, body = call_app("POST", "/api/v1/backtest/crypto-walk-forward", base)
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"
    base["train_size"] = 60
    base["timeframe"] = "7m"
    status, body = call_app("POST", "/api/v1/backtest/crypto-walk-forward", base)
    assert status == "400 Bad Request"
    assert body["error"] == "INVALID_REQUEST"



def test_live_paper_valuation_uses_verified_delta_marks_only(tmp_path, monkeypatch):
    from aashu_quantum.api import server

    class FakeDelta:
        def ticker(self, symbol):
            assert symbol == "BTCUSD"
            return {
                "provider": "DELTA_EXCHANGE_INDIA",
                "last_price": 110.0,
                "data_kind": "LIVE_PUBLIC_TICKER",
                "live_verified": True,
            }

    monkeypatch.setattr(server, "PUBLIC_DELTA", FakeDelta())
    app = create_app(tmp_path / "paper-live-valuation.sqlite3")
    order = {
        "request_id": "live-valuation-buy",
        "symbol": "BTCUSD",
        "side": "BUY",
        "quantity": 1,
        "reference_price": 100,
        "stop_price": 99,
    }
    def request(method, path, payload=None):
        body = b"" if payload is None else json.dumps(payload).encode()
        captured = {}
        def start_response(status, headers):
            captured["status"] = status
        response = b"".join(app({
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "CONTENT_TYPE": "application/json",
            "CONTENT_LENGTH": str(len(body)),
            "wsgi.input": io.BytesIO(body),
        }, start_response))
        return captured["status"], json.loads(response)

    assert request("POST", "/api/v1/paper/orders", order)[1]["executed"] is True
    status, valuation = request("GET", "/api/v1/paper/portfolio/live-valuation")
    assert status == "200 OK"
    assert valuation["status"] == "LIVE_MARKS_COMPLETE"
    assert valuation["live_verified"] is True
    assert valuation["unrealized_pnl"] > 0
    assert valuation["provider_by_symbol"]["BTCUSD"]["live_verified"] is True
    assert valuation["live_orders_enabled"] is False


def test_live_paper_valuation_reports_missing_marks_without_fabricating_pnl(tmp_path, monkeypatch):
    from aashu_quantum.api import server

    class UnavailableDelta:
        def ticker(self, symbol):
            raise server.DeltaExchangeError("unavailable")

    monkeypatch.setattr(server, "PUBLIC_DELTA", UnavailableDelta())
    app = create_app(tmp_path / "paper-live-valuation-missing.sqlite3")
    order = {
        "request_id": "missing-live-mark-buy",
        "symbol": "BTCUSD",
        "side": "BUY",
        "quantity": 1,
        "reference_price": 100,
        "stop_price": 99,
    }
    body = json.dumps(order).encode()
    app({
        "REQUEST_METHOD": "POST",
        "PATH_INFO": "/api/v1/paper/orders",
        "CONTENT_TYPE": "application/json",
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
    }, lambda status, headers: None)
    captured = {}
    def start_response(status, headers):
        captured["status"] = status
    response = b"".join(app({
        "REQUEST_METHOD": "GET",
        "PATH_INFO": "/api/v1/paper/portfolio/live-valuation",
        "CONTENT_LENGTH": "0",
        "wsgi.input": io.BytesIO(),
    }, start_response))
    valuation = json.loads(response)
    assert captured["status"] == "200 OK"
    assert valuation["status"] == "PARTIAL_OR_UNAVAILABLE"
    assert valuation["live_verified"] is False
    assert valuation["unrealized_pnl"] is None
    assert valuation["missing_symbols"] == ["BTCUSD"]
    assert valuation["live_orders_enabled"] is False
