"""Persistent, local SQLite paper portfolio. No broker or live-order integration."""
from __future__ import annotations

import math
import sqlite3
from pathlib import Path
from typing import Any

from aashu_quantum.risk.gate import PaperOrderRequest, RiskLimits
from aashu_quantum.risk.portfolio import evaluate_portfolio_order

DEFAULT_STARTING_CASH = 100_000.0


class PaperLedger:
    """Atomic paper-only ledger with idempotent order submission.

    Positions are long-only and valued at average cost. Market marks and
    unrealized P&L are intentionally not fabricated when no verified feed exists.
    """

    def __init__(self, path: str | Path, starting_cash: float = DEFAULT_STARTING_CASH):
        if isinstance(starting_cash, bool) or not isinstance(starting_cash, (int, float)) or not math.isfinite(starting_cash) or starting_cash <= 0:
            raise ValueError("starting_cash must be a finite positive number")
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS account (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    cash REAL NOT NULL,
                    fees_paid REAL NOT NULL DEFAULT 0,
                    realized_pnl REAL NOT NULL DEFAULT 0,
                    day_start_equity REAL NOT NULL DEFAULT 100000,
                    peak_equity REAL NOT NULL DEFAULT 100000,
                    kill_switch INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS positions (
                    symbol TEXT PRIMARY KEY,
                    quantity REAL NOT NULL CHECK (quantity > 0),
                    average_cost REAL NOT NULL CHECK (average_cost > 0)
                );
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL CHECK (side IN ('BUY','SELL')),
                    quantity REAL NOT NULL,
                    fill_price REAL NOT NULL,
                    fee REAL NOT NULL,
                    realized_pnl REAL NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
                );
            """)
            columns = {row["name"] for row in db.execute("PRAGMA table_info(account)").fetchall()}
            if "day_start_equity" not in columns:
                db.execute("ALTER TABLE account ADD COLUMN day_start_equity REAL NOT NULL DEFAULT 100000")
            if "peak_equity" not in columns:
                db.execute("ALTER TABLE account ADD COLUMN peak_equity REAL NOT NULL DEFAULT 100000")
            db.execute("INSERT OR IGNORE INTO account(id,cash,day_start_equity,peak_equity) VALUES(1,?,?,?)",
                       (float(starting_cash), float(starting_cash), float(starting_cash)))

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=10.0, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db

    @staticmethod
    def _snapshot(db: sqlite3.Connection) -> dict[str, Any]:
        account = db.execute("SELECT * FROM account WHERE id=1").fetchone()
        rows = db.execute("SELECT symbol,quantity,average_cost FROM positions ORDER BY symbol").fetchall()
        positions = {r["symbol"]: {"quantity": r["quantity"], "average_cost": r["average_cost"],
                                    "market_value_at_cost": r["quantity"] * r["average_cost"]} for r in rows}
        gross = sum(p["market_value_at_cost"] for p in positions.values())
        cash = float(account["cash"])
        equity = cash + gross
        return {
            "mode": "PAPER_ONLY", "cash": cash, "equity_at_cost": equity,
            "gross_exposure": gross, "fees_paid": float(account["fees_paid"]),
            "realized_pnl": float(account["realized_pnl"]),
            "day_start_equity": float(account["day_start_equity"]),
            "peak_equity": float(account["peak_equity"]),
            "unrealized_pnl": 0.0, "unrealized_pnl_status": "NOT_MARKED_NO_VERIFIED_PRICE_FEED",
            "kill_switch": bool(account["kill_switch"]), "positions": positions,
            "live_orders_enabled": False,
        }

    def portfolio(self) -> dict[str, Any]:
        with self._connect() as db:
            return self._snapshot(db)

    def journal(self, limit: int = 100) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer from 1 to 500")
        with self._connect() as db:
            rows = db.execute(
                "SELECT id,idempotency_key,symbol,side,quantity,fill_price,fee,realized_pnl,created_at "
                "FROM trades ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(row) for row in rows]

    def submit(self, request: PaperOrderRequest, idempotency_key: str, *,
               limits: RiskLimits = RiskLimits(), fee_rate: float = 0.0005) -> dict[str, Any]:
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 100:
            return {"executed": False, "reason": "INVALID_IDEMPOTENCY_KEY", "mode": "PAPER_ONLY"}
        if isinstance(fee_rate, bool) or not isinstance(fee_rate, (int, float)) or not math.isfinite(fee_rate) or not 0 <= fee_rate < 1:
            return {"executed": False, "reason": "INVALID_FEE_RATE", "mode": "PAPER_ONLY"}
        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("SELECT * FROM trades WHERE idempotency_key=?", (idempotency_key,)).fetchone()
            if prior:
                db.rollback()
                return {"executed": False, "reason": "DUPLICATE_REQUEST", "mode": "PAPER_ONLY", "existing_trade": dict(prior)}
            snap = self._snapshot(db)
            if snap["kill_switch"]:
                db.rollback()
                return {"executed": False, "reason": "KILL_SWITCH_ACTIVE", "mode": "PAPER_ONLY"}
            account = {
                "equity": snap["equity_at_cost"], "day_start_equity": snap["day_start_equity"],
                "peak_equity": max(snap["peak_equity"], snap["equity_at_cost"]),
                "gross_exposure": snap["gross_exposure"],
                "kill_switch": snap["kill_switch"],
            }
            check = evaluate_portfolio_order(request, account, limits=limits)
            if not check["approved"]:
                db.rollback()
                return {"executed": False, **check, "mode": "PAPER_ONLY", "live_order_created": False}
            if request.side == "SELL":
                pos = db.execute("SELECT quantity,average_cost FROM positions WHERE symbol=?", (request.symbol,)).fetchone()
                if pos is None or request.quantity > pos["quantity"] + 1e-12:
                    db.rollback()
                    return {"executed": False, "reason": "INSUFFICIENT_LONG_POSITION", "mode": "PAPER_ONLY"}
            notional = float(request.quantity) * float(request.reference_price)
            fee = notional * float(fee_rate)
            cash = snap["cash"]
            realized = 0.0
            if request.side == "BUY":
                total_cost = notional + fee
                if total_cost > cash + 1e-9:
                    db.rollback()
                    return {"executed": False, "reason": "INSUFFICIENT_CASH", "mode": "PAPER_ONLY"}
                old = db.execute("SELECT quantity,average_cost FROM positions WHERE symbol=?", (request.symbol,)).fetchone()
                old_qty = float(old["quantity"]) if old else 0.0
                old_cost = float(old["average_cost"]) if old else 0.0
                new_qty = old_qty + float(request.quantity)
                avg = (old_qty * old_cost + notional) / new_qty
                db.execute("INSERT INTO positions(symbol,quantity,average_cost) VALUES(?,?,?) "
                           "ON CONFLICT(symbol) DO UPDATE SET quantity=excluded.quantity,average_cost=excluded.average_cost",
                           (request.symbol, new_qty, avg))
                next_cash = cash - total_cost
            else:
                pos = db.execute("SELECT quantity,average_cost FROM positions WHERE symbol=?", (request.symbol,)).fetchone()
                realized = (float(request.reference_price) - float(pos["average_cost"])) * float(request.quantity) - fee
                remaining = float(pos["quantity"]) - float(request.quantity)
                if remaining <= 1e-12:
                    db.execute("DELETE FROM positions WHERE symbol=?", (request.symbol,))
                else:
                    db.execute("UPDATE positions SET quantity=? WHERE symbol=?", (remaining, request.symbol))
                next_cash = cash + notional - fee
            next_gross_row = db.execute("SELECT SUM(quantity * average_cost) AS gross FROM positions").fetchone()
            next_equity = next_cash + float(next_gross_row["gross"] or 0.0)
            db.execute("UPDATE account SET cash=?,fees_paid=fees_paid+?,realized_pnl=realized_pnl+?,"
                       "peak_equity=MAX(peak_equity,?) WHERE id=1",
                       (next_cash, fee, realized, next_equity))
            cur = db.execute("INSERT INTO trades(idempotency_key,symbol,side,quantity,fill_price,fee,realized_pnl) "
                             "VALUES(?,?,?,?,?,?,?)",
                             (idempotency_key, request.symbol, request.side, float(request.quantity),
                              float(request.reference_price), fee, realized))
            result = {"executed": True, "mode": "PAPER_ONLY", "live_order_created": False,
                      "trade_id": cur.lastrowid, "symbol": request.symbol, "side": request.side,
                      "quantity": float(request.quantity), "reference_price_fill": float(request.reference_price),
                      "fee": fee, "realized_pnl": realized, "fill_type": "SIMULATED_REFERENCE_PRICE"}
            db.commit()
            result["portfolio"] = self._snapshot(db)
            return result
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
