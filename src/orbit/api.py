"""Read-only data for the portal's Orbit pages."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Optional

from src.orbit import config, store


def _json(v, default=None):
    try:
        return json.loads(v) if isinstance(v, str) else (v if v is not None else default)
    except (TypeError, ValueError):
        return default


def summary(db_path: Optional[Path] = None) -> dict:
    store.init(db_path)
    cfg = config.load()
    settings = {r["key"]: _json(r["value"]) for r in store.rows("SELECT key, value FROM orbit_settings", (), db_path)}
    last = store.one("SELECT * FROM orbit_runs ORDER BY run_date DESC LIMIT 1", (), db_path)
    eq = store.rows("SELECT * FROM orbit_equity ORDER BY date", (), db_path)
    start_cap = float(settings.get("start_capital_usd", cfg["forward_test"]["start_capital_usd"]))
    out = dict(strategy="Orbit", version=cfg["version"], started=settings.get("start_date"), start_capital=start_cap,
               selection=settings.get("selection") or [], last_run=None, account=None, positions=[], pending=[])
    if last:
        last["selection"] = _json(last.get("selection"), [])
        out["last_run"] = last
    if eq:
        e0, e1 = eq[0], eq[-1]
        peak, mdd = 0.0, 0.0
        for r in eq:
            peak = max(peak, r["equity"]); mdd = min(mdd, r["equity"] / peak - 1)
        bench_ret = (e1["benchmark_close"] / e0["benchmark_close"] - 1) if e0.get("benchmark_close") else None
        out["account"] = dict(equity=e1["equity"], cash=e1["cash"], invested=e1["holdings_value"], invested_pct=e1["invested_pct"],
                              return_pct=e1["equity"] / start_cap - 1, benchmark=cfg["forward_test"]["benchmark"],
                              benchmark_return_pct=bench_ret, max_drawdown_pct=mdd, days=len(eq), as_of=e1["date"])
        out["positions"] = store.rows("SELECT * FROM orbit_positions ORDER BY ticker", (), db_path)
    out["pending"] = store.rows("SELECT * FROM orbit_signals WHERE status = 'PENDING' ORDER BY ticker", (), db_path)
    out["rules"] = dict(candidates=config.candidates(), hold_fraction=cfg["selection"]["hold_fraction"],
                        cost_rate=cfg["forward_test"]["cost_rate"])
    return out


def signals(limit: int = 500, db_path: Optional[Path] = None) -> list[dict]:
    store.init(db_path)
    return store.rows("SELECT * FROM orbit_signals ORDER BY signal_date DESC, ticker LIMIT ?", (int(limit),), db_path)


def trades(limit: int = 500, db_path: Optional[Path] = None) -> list[dict]:
    store.init(db_path)
    return store.rows("SELECT * FROM orbit_trades ORDER BY trade_date DESC, id DESC LIMIT ?", (int(limit),), db_path)


def equity(db_path: Optional[Path] = None) -> list[dict]:
    store.init(db_path)
    return store.rows("SELECT * FROM orbit_equity ORDER BY date", (), db_path)


def rankings(db_path: Optional[Path] = None) -> dict:
    store.init(db_path)
    d = store.one("SELECT MAX(rank_date) AS d FROM orbit_rankings", (), db_path)
    if not d or not d["d"]:
        return dict(date=None, rows=[])
    rows = store.rows("SELECT * FROM orbit_rankings WHERE rank_date = ? ORDER BY CASE WHEN rank IS NULL THEN 999 ELSE rank END, ticker",
                      (d["d"],), db_path)
    return dict(date=d["d"], rows=rows)


def runs(limit: int = 60, db_path: Optional[Path] = None) -> list[dict]:
    store.init(db_path)
    return store.rows("SELECT * FROM orbit_runs ORDER BY run_date DESC LIMIT ?", (int(limit),), db_path)
