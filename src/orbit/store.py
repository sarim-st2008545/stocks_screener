"""Orbit tables (Neon Postgres in production, SQLite locally). All Orbit data lives in orbit_* tables;
the old Universe/Galaxy tables are left untouched."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Optional

from src import db

_TABLES = [
    """CREATE TABLE IF NOT EXISTS orbit_settings (
        key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
    """CREATE TABLE IF NOT EXISTS orbit_runs (
        run_date TEXT PRIMARY KEY, run_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        gear REAL, spx_ok INTEGER, dxy_ok INTEGER, yield_ok INTEGER,
        spx REAL, spx_sma REAL, dxy REAL, dxy_sma REAL, tnx REAL, tnx_change REAL,
        rebalance INTEGER DEFAULT 0, selection TEXT, equity REAL, signals_count INTEGER DEFAULT 0, notes TEXT)""",
    """CREATE TABLE IF NOT EXISTS orbit_rankings (
        id {ID}, rank_date TEXT NOT NULL, ticker TEXT NOT NULL, revenue_growth REAL, fy_end TEXT, filed TEXT,
        revenue REAL, prior_revenue REAL, unit TEXT, rank INTEGER, selected INTEGER DEFAULT 0, eligible INTEGER DEFAULT 1, note TEXT,
        UNIQUE(rank_date, ticker))""",
    """CREATE TABLE IF NOT EXISTS orbit_signals (
        id {ID}, signal_date TEXT NOT NULL, exec_date TEXT NOT NULL, ticker TEXT NOT NULL,
        action TEXT NOT NULL, reason TEXT, prev_weight REAL, target_weight REAL, gear REAL, signal_price REAL,
        status TEXT DEFAULT 'PENDING', exec_price REAL, shares REAL, value REAL, notified INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, UNIQUE(signal_date, ticker))""",
    """CREATE TABLE IF NOT EXISTS orbit_positions (
        ticker TEXT PRIMARY KEY, shares REAL NOT NULL, cost_basis REAL NOT NULL, opened_date TEXT,
        last_price REAL, market_value REAL, weight REAL, price_date TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
    """CREATE TABLE IF NOT EXISTS orbit_trades (
        id {ID}, trade_date TEXT NOT NULL, ticker TEXT NOT NULL, side TEXT NOT NULL, shares REAL NOT NULL,
        price REAL NOT NULL, value REAL NOT NULL, cost REAL NOT NULL, signal_id INTEGER, realized_pnl REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
    """CREATE TABLE IF NOT EXISTS orbit_equity (
        date TEXT PRIMARY KEY, cash REAL, holdings_value REAL, equity REAL, invested_pct REAL, gear REAL,
        benchmark_close REAL, n_holdings INTEGER)""",
]


def connect(db_path: Optional[Path] = None):
    return db.get_connection(db_path)


def init(db_path: Optional[Path] = None):
    conn = connect(db_path); cur = conn.cursor()
    idcol = "SERIAL PRIMARY KEY" if db.is_postgres() else "INTEGER PRIMARY KEY AUTOINCREMENT"
    for s in _TABLES:
        cur.execute(s.replace("{ID}", idcol))
    conn.commit(); conn.close()


def rows(sql: str, params: tuple = (), db_path: Optional[Path] = None) -> list[dict]:
    conn = connect(db_path); cur = conn.cursor()
    cur.execute(sql, params); out = [dict(r) for r in cur.fetchall()]
    conn.close(); return out


def one(sql: str, params: tuple = (), db_path: Optional[Path] = None) -> Optional[dict]:
    r = rows(sql, params, db_path)
    return r[0] if r else None


def _plain(v):
    """numpy scalars -> Python types (psycopg2 cannot adapt numpy.float64 / numpy.bool_)."""
    if hasattr(v, "item") and type(v).__module__ == "numpy":
        return v.item()
    return v


def execute_many(statements: list[tuple[str, tuple]], db_path: Optional[Path] = None):
    """Run several writes in one transaction (all or nothing)."""
    conn = connect(db_path); cur = conn.cursor()
    try:
        for sql, params in statements:
            cur.execute(sql, tuple(_plain(p) for p in params))
        conn.commit()
    except Exception:
        conn.rollback(); raise
    finally:
        conn.close()


def get_setting(key: str, default: Any = None, db_path: Optional[Path] = None) -> Any:
    r = one("SELECT value FROM orbit_settings WHERE key = ?", (key,), db_path)
    return json.loads(r["value"]) if r else default


def setting_stmt(key: str, value: Any) -> tuple[str, tuple]:
    return ("INSERT INTO orbit_settings (key, value, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP", (key, json.dumps(value)))
