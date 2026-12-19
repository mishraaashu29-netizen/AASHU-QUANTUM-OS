"""Persistent SQLite paper-trading ledger. No broker or live order integration."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import io
import json
import math
import os
import sqlite3
from pathlib import Path
from typing import Any

from aashu_quantum.quant.paper_execution import execute_paper_order
from aashu_quantum.risk.gate import PaperOrderRequest

DEFAULT_STARTING_CASH = 100_000.0


class PaperLedger:
    """Atomic, local-only virtual portfolio and trade journal."""

    def __init__(self, database_path: str | Path | None = None, starting_cash: float = DEFAULT_STARTING_CASH):
        if isinstance(starting_cash, bool) or not isinstance(starting_cash, (int, float)) or not math.isfinite(starting_cash) or starting_cash <= 0:
            raise ValueError("starting_cash must be finite and positive")
        if database_path is None:
            database_path = os.environ.get("AASHU_QUANTUM_DB", ".aashu_quantum/paper_ledger.sqlite3")
        self.path = str(database_path)
        self._memory_connection = None
        if self.path == ":memory:":
            self._memory_connection = sqlite3.connect(":memory:", timeout=10.0)
            self._memory_connection.row_factory = sqlite3.Row
            self._memory_connection.execute("PRAGMA foreign_keys=ON")
        else:
            Path(self.path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self.starting_cash = float(starting_cash)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        if self._memory_connection is not None:
            return self._memory_connection
        db = sqlite3.connect(self.path, timeout=10.0)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def _initialize(self) -> None:
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS portfolio (
                id INTEGER PRIMARY KEY CHECK(id=1), cash REAL NOT NULL,
                equity REAL NOT NULL, day_start_equity REAL NOT NULL,
                peak_equity REAL NOT NULL, gross_exposure REAL NOT NULL,
                positions_json TEXT NOT NULL, avg_costs_json TEXT NOT NULL,
                realized_pnl REAL NOT NULL, fees_paid REAL NOT NULL,
                kill_switch INTEGER NOT NULL DEFAULT 0)""")
            db.execute("""CREATE TABLE IF NOT EXISTS trades (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT NOT NULL UNIQUE, symbol TEXT NOT NULL,
                side TEXT NOT NULL, quantity REAL NOT NULL, fill_price REAL NOT NULL,
                fee REAL NOT NULL, realized_pnl REAL NOT NULL,
                created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                mode TEXT NOT NULL CHECK(mode='PAPER_ONLY'))""")
            db.execute("INSERT OR IGNORE INTO portfolio VALUES (1,?,?,?,?,?,?,?,?,?,0)",
                       (self.starting_cash, self.starting_cash, self.starting_cash,
                        self.starting_cash, 0.0, "{}", "{}", 0.0, 0.0))

    def _connect_snapshot(self):
        return self._connect()

    def snapshot(self) -> dict[str, Any]:
        with self._connect() as db:
            row = db.execute("SELECT * FROM portfolio WHERE id=1").fetchone()
            trades = db.execute("SELECT * FROM trades ORDER BY sequence DESC LIMIT 100").fetchall()
        positions = json.loads(row["positions_json"])
        avg_costs = json.loads(row["avg_costs_json"])
        return {
            "mode": "PAPER_ONLY", "starting_cash": self.starting_cash,
            "cash": row["cash"], "equity_at_cost": row["equity"],
            "gross_exposure_at_cost": row["gross_exposure"],
            "positions": [{"symbol": s, "quantity": q, "average_cost": avg_costs.get(s, 0.0)}
                          for s, q in sorted(positions.items())],
            "realized_pnl_after_fees": row["realized_pnl"],
            "fees_paid": row["fees_paid"], "kill_switch": bool(row["kill_switch"]),
            "trades": [dict(t) for t in trades],
            "live_orders_enabled": False,
        }

    def set_kill_switch(self, enabled: bool) -> dict[str, Any]:
        if not isinstance(enabled, bool):
            raise ValueError("enabled must be boolean")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("UPDATE portfolio SET kill_switch=? WHERE id=1", (int(enabled),))
            db.commit()
        return {"kill_switch": enabled, "mode": "PAPER_ONLY", "live_orders_enabled": False}

    def export_trades_csv(self, limit: int = 10000) -> str:
        """Return at most 10,000 newest-first paper trades as CSV."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10000:
            raise ValueError("limit must be an integer from 1 to 10000")
        with self._connect() as db:
            rows = db.execute(
                "SELECT sequence,request_id,symbol,side,quantity,fill_price,fee,realized_pnl,created_at,mode "
                "FROM trades ORDER BY sequence DESC LIMIT ?", (limit,)
            ).fetchall()
        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(["sequence", "request_id", "symbol", "side", "quantity", "fill_price", "fee", "realized_pnl", "created_at", "mode"])
        writer.writerows([tuple(row) for row in rows])
        return output.getvalue()


    def valuation(self, mark_prices: dict[str, float]) -> dict[str, Any]:
        """Calculate non-persistent valuation from explicitly user-supplied, unverified marks."""
        if not isinstance(mark_prices, dict):
            raise ValueError("mark_prices must be an object mapping symbols to positive prices")
        normalized: dict[str, float] = {}
        for symbol, price in mark_prices.items():
            if not isinstance(symbol, str) or not symbol or len(symbol) > 40:
                raise ValueError("mark price symbols must be non-empty strings up to 40 characters")
            if isinstance(price, bool) or not isinstance(price, (int, float)) or not math.isfinite(price) or price <= 0:
                raise ValueError(f"mark price for {symbol} must be finite and positive")
            normalized[symbol] = float(price)
        portfolio = self.snapshot()
        positions = portfolio["positions"]
        held_symbols = {position["symbol"] for position in positions}
        unknown = sorted(set(normalized) - held_symbols)
        if unknown:
            raise ValueError("mark prices supplied for symbols without open positions: " + ", ".join(unknown))
        missing = sorted(held_symbols - set(normalized))
        valued_positions = []
        unrealized = 0.0
        market_value = 0.0
        for position in positions:
            symbol = position["symbol"]
            mark = normalized.get(symbol)
            if mark is None:
                valued_positions.append({**position, "mark_price": None, "market_value": None, "unrealized_pnl": None})
                continue
            value = position["quantity"] * mark
            pnl = (mark - position["average_cost"]) * position["quantity"]
            market_value += value
            unrealized += pnl
            valued_positions.append({**position, "mark_price": mark, "market_value": value, "unrealized_pnl": pnl})
        complete = not missing
        return {
            "mode": "PAPER_ONLY",
            "valuation_time_utc": datetime.now(timezone.utc).isoformat(),
            "data_kind": "USER_SUPPLIED_UNVERIFIED_MARKS",
            "live_verified": False,
            "complete": complete,
            "missing_symbols": missing,
            "positions": valued_positions,
            "cash": portfolio["cash"],
            "market_value": market_value if complete else None,
            "equity": portfolio["cash"] + market_value if complete else None,
            "unrealized_pnl": unrealized if complete else None,
            "realized_pnl_after_fees": portfolio["realized_pnl_after_fees"],
            "total_pnl_after_fees": portfolio["realized_pnl_after_fees"] + unrealized if complete else None,
            "live_orders_enabled": False,
        }

    def execute(self, payload: dict[str, Any]) -> dict[str, Any]:
        request_id = payload.get("request_id")
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 100:
            return {"executed": False, "reason": "REQUEST_ID_REQUIRED", "mode": "PAPER_ONLY"}
        try:
            request = PaperOrderRequest(
                symbol=payload["symbol"], side=payload["side"],
                quantity=payload["quantity"], reference_price=payload["reference_price"],
                stop_price=payload["stop_price"],
            )
        except (KeyError, TypeError):
            return {"executed": False, "reason": "INVALID_ORDER_FIELDS", "mode": "PAPER_ONLY"}
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM trades WHERE request_id=?", (request_id,)).fetchone():
                db.rollback()
                return {"executed": False, "reason": "DUPLICATE_REQUEST_ID", "mode": "PAPER_ONLY"}
            row = db.execute("SELECT * FROM portfolio WHERE id=1").fetchone()
            positions = json.loads(row["positions_json"])
            avg_costs = json.loads(row["avg_costs_json"])
            if request.side == "SELL":
                held = positions.get(request.symbol, 0.0)
                if isinstance(request.quantity, bool) or not isinstance(request.quantity, (int, float)) or request.quantity > held:
                    db.rollback()
                    return {"executed": False, "reason": "SELL_EXCEEDS_LONG_POSITION", "mode": "PAPER_ONLY"}
            account = {
                "cash": row["cash"], "equity": row["equity"],
                "day_start_equity": row["day_start_equity"], "peak_equity": row["peak_equity"],
                "gross_exposure": row["gross_exposure"], "positions": positions,
                "kill_switch": bool(row["kill_switch"]), "fees_paid": row["fees_paid"],
            }
            result = execute_paper_order(request, account)
            if not result.get("executed"):
                db.rollback()
                return result
            trade = result["trade"]
            fee = float(trade["fee"])
            realized_delta = 0.0
            if request.side == "BUY":
                old_qty = positions.get(request.symbol, 0.0)
                old_cost = avg_costs.get(request.symbol, 0.0)
                new_qty = old_qty + float(request.quantity)
                avg_costs[request.symbol] = (old_qty * old_cost + float(request.quantity) * float(request.reference_price) + fee) / new_qty
            else:
                old_cost = avg_costs[request.symbol]
                realized_delta = (float(request.reference_price) - old_cost) * float(request.quantity) - fee
                remaining = positions[request.symbol] - float(request.quantity)
                if remaining <= 1e-12:
                    avg_costs.pop(request.symbol, None)
                else:
                    avg_costs[request.symbol] = old_cost
            positions = result["account"]["positions"]
            gross = sum(abs(q * avg_costs.get(s, 0.0)) for s, q in positions.items())
            equity = float(result["account"]["cash"]) + gross
            realized = float(row["realized_pnl"]) + realized_delta
            db.execute("""UPDATE portfolio SET cash=?, equity=?, gross_exposure=?,
                positions_json=?, avg_costs_json=?, realized_pnl=?, fees_paid=? WHERE id=1""",
                (result["account"]["cash"], equity, gross, json.dumps(positions, allow_nan=False),
                 json.dumps(avg_costs, allow_nan=False), realized, result["account"]["fees_paid"]))
            db.execute("""INSERT INTO trades(request_id,symbol,side,quantity,fill_price,fee,realized_pnl,mode)
                VALUES(?,?,?,?,?,?,?,'PAPER_ONLY')""",
                (request_id, request.symbol, request.side, float(request.quantity),
                 float(request.reference_price), fee, realized_delta))
            db.commit()
            return {"executed": True, "mode": "PAPER_ONLY", "trade": trade,
                    "realized_pnl_delta": realized_delta, "live_order_created": False}
