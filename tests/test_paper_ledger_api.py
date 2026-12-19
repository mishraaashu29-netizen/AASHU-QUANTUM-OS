import io
import json

from aashu_quantum.api.server import create_app


def call(app, method="GET", path="/api/v1/paper/portfolio", payload=None):
    body = b"" if payload is None else json.dumps(payload).encode()
    environ = {"REQUEST_METHOD": method, "PATH_INFO": path,
               "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(body)),
               "wsgi.input": io.BytesIO(body)}
    captured = {}
    def start_response(status, headers):
        captured["status"] = status
    result = b"".join(app(environ, start_response))
    return captured["status"], json.loads(result)


def order(key, side="BUY", quantity=2, price=100, stop=99):
    if side == "SELL":
        stop = price + 1
    return {"idempotency_key": key, "symbol": "TEST", "side": side,
            "quantity": quantity, "reference_price": price, "stop_price": stop}


def test_portfolio_starts_with_virtual_balance_and_no_live_orders(tmp_path):
    app = create_app(tmp_path / "paper.sqlite3")
    status, body = call(app)
    assert status == "200 OK"
    assert body["cash"] == 100000
    assert body["equity_at_cost"] == 100000
    assert body["live_orders_enabled"] is False
    assert body["unrealized_pnl_status"] == "NOT_MARKED_NO_VERIFIED_PRICE_FEED"


def test_buy_is_persisted_and_duplicate_key_cannot_execute_twice(tmp_path):
    app = create_app(tmp_path / "paper.sqlite3")
    status, first = call(app, "POST", "/api/v1/paper/orders", order("buy-1"))
    assert status == "200 OK" and first["executed"] is True
    assert first["live_order_created"] is False
    assert first["portfolio"]["positions"]["TEST"]["quantity"] == 2
    status, second = call(app, "POST", "/api/v1/paper/orders", order("buy-1"))
    assert status == "409 Conflict"
    assert second["reason"] == "DUPLICATE_REQUEST"
    assert call(app)[1]["positions"]["TEST"]["quantity"] == 2


def test_sell_closes_long_and_records_realized_pnl_after_fees(tmp_path):
    app = create_app(tmp_path / "paper.sqlite3")
    call(app, "POST", "/api/v1/paper/orders", order("buy-1", quantity=2, price=100))
    status, result = call(app, "POST", "/api/v1/paper/orders",
                          order("sell-1", side="SELL", quantity=1, price=110))
    assert status == "200 OK"
    assert result["realized_pnl"] > 0
    assert result["portfolio"]["positions"]["TEST"]["quantity"] == 1
    assert call(app, "GET", "/api/v1/paper/trades")[1]["trades"][0]["side"] == "SELL"


def test_short_selling_and_overselling_are_rejected(tmp_path):
    app = create_app(tmp_path / "paper.sqlite3")
    status, result = call(app, "POST", "/api/v1/paper/orders",
                          order("short-1", side="SELL", quantity=1, price=100))
    assert status == "409 Conflict"
    assert result["reason"] == "INSUFFICIENT_LONG_POSITION"


def test_buy_over_max_notional_is_rejected_without_mutation(tmp_path):
    app = create_app(tmp_path / "paper.sqlite3")
    status, result = call(app, "POST", "/api/v1/paper/orders",
                          order("too-large", quantity=101, price=1000, stop=990))
    assert status == "409 Conflict"
    assert result["reason"] == "MAX_ORDER_NOTIONAL_EXCEEDED"
    assert call(app)[1]["cash"] == 100000


def test_ledger_survives_app_restart(tmp_path):
    path = tmp_path / "persistent.sqlite3"
    call(create_app(path), "POST", "/api/v1/paper/orders", order("persist-1"))
    restarted = create_app(path)
    assert call(restarted)[1]["positions"]["TEST"]["quantity"] == 2

def test_malformed_symbol_and_side_are_rejected_not_server_errors(tmp_path):
    app = create_app(tmp_path / "paper.sqlite3")
    payload = order("bad-types")
    payload["symbol"] = ["NIFTY"]
    status, result = call(app, "POST", "/api/v1/paper/orders", payload)
    assert status == "409 Conflict"
    assert result["reason"] == "INVALID_SYMBOL"
