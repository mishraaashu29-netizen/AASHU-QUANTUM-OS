import json

from aashu_quantum.paper.ledger import PaperLedger


def order(request_id="one", **changes):
    value = {"request_id": request_id, "symbol": "DEMO", "side": "BUY",
             "quantity": 2, "reference_price": 100.0, "stop_price": 99.0}
    value.update(changes)
    return value


def test_persistent_buy_and_snapshot(tmp_path):
    path = tmp_path / "ledger.sqlite3"
    ledger = PaperLedger(path)
    result = ledger.execute(order())
    assert result["executed"] is True
    snap = PaperLedger(path).snapshot()
    assert snap["cash"] == 100000 - 200 - 0.1
    assert snap["positions"] == [{"symbol": "DEMO", "quantity": 2.0, "average_cost": 100.05}]
    assert snap["live_orders_enabled"] is False


def test_sell_records_realized_pnl_after_fees(tmp_path):
    ledger = PaperLedger(tmp_path / "ledger.sqlite3")
    assert ledger.execute(order())["executed"]
    result = ledger.execute(order("two", side="SELL", reference_price=110, stop_price=111))
    assert result["executed"]
    assert round(result["realized_pnl_delta"], 2) == 19.79
    snap = ledger.snapshot()
    assert snap["positions"] == []
    assert round(snap["realized_pnl_after_fees"], 2) == 19.79


def test_sell_cannot_create_short_position(tmp_path):
    result = PaperLedger(tmp_path / "ledger.sqlite3").execute(
        order(side="SELL", stop_price=101))
    assert result["reason"] == "SELL_EXCEEDS_LONG_POSITION"


def test_request_id_prevents_duplicate_execution(tmp_path):
    ledger = PaperLedger(tmp_path / "ledger.sqlite3")
    assert ledger.execute(order())["executed"]
    duplicate = ledger.execute(order())
    assert duplicate["reason"] == "DUPLICATE_REQUEST_ID"
    assert len(ledger.snapshot()["trades"]) == 1


def test_rejected_order_does_not_create_trade(tmp_path):
    ledger = PaperLedger(tmp_path / "ledger.sqlite3")
    result = ledger.execute(order(quantity=1000))
    assert not result["executed"]
    assert ledger.snapshot()["trades"] == []


def test_kill_switch_blocks_execution(tmp_path):
    ledger = PaperLedger(tmp_path / "ledger.sqlite3")
    with ledger._connect() as db:
        db.execute("UPDATE portfolio SET kill_switch=1 WHERE id=1")
    result = ledger.execute(order())
    assert result["reason"] == "KILL_SWITCH_ACTIVE"


def test_kill_switch_can_be_enabled_and_disabled(tmp_path):
    ledger = PaperLedger(tmp_path / "ledger.sqlite3")
    assert ledger.set_kill_switch(True)["kill_switch"] is True
    blocked = ledger.execute(order("blocked"))
    assert blocked["reason"] == "KILL_SWITCH_ACTIVE"
    assert ledger.set_kill_switch(False)["kill_switch"] is False
    assert ledger.execute(order("allowed"))["executed"] is True


def test_trade_csv_export_contains_header_and_trade(tmp_path):
    ledger = PaperLedger(tmp_path / "ledger.sqlite3")
    ledger.execute(order("csv-order"))
    exported = ledger.export_trades_csv()
    assert "request_id,symbol,side" in exported
    assert "csv-order,DEMO,BUY" in exported


def test_valuation_calculates_unrealized_and_total_pnl_without_mutation(tmp_path):
    ledger = PaperLedger(tmp_path / "ledger.sqlite3")
    assert ledger.execute(order())[ "executed" ]
    before = ledger.snapshot()
    report = ledger.valuation({"DEMO": 110})
    assert report["complete"] is True
    assert report["data_kind"] == "USER_SUPPLIED_UNVERIFIED_MARKS"
    assert report["live_verified"] is False
    assert report["market_value"] == 220
    assert round(report["unrealized_pnl"], 2) == 19.9
    assert round(report["total_pnl_after_fees"], 2) == 19.9
    assert ledger.snapshot() == before


def test_valuation_partial_marks_do_not_claim_total_equity(tmp_path):
    ledger = PaperLedger(tmp_path / "ledger.sqlite3")
    ledger.execute(order())
    ledger.execute(order("second", symbol="OTHER", reference_price=50, stop_price=49.5))
    report = ledger.valuation({"DEMO": 105})
    assert report["complete"] is False
    assert report["missing_symbols"] == ["OTHER"]
    assert report["equity"] is None
    assert report["unrealized_pnl"] is None


def test_valuation_rejects_unknown_or_invalid_prices(tmp_path):
    ledger = PaperLedger(tmp_path / "ledger.sqlite3")
    ledger.execute(order())
    import pytest
    with pytest.raises(ValueError):
        ledger.valuation({"OTHER": 10})
    with pytest.raises(ValueError):
        ledger.valuation({"DEMO": float("nan")})
