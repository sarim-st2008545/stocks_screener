"""Orbit daily engine. Run once after each US market close (idempotent; catches up on missed days).

For each completed trading day D (in order):
  1. Fill the orders signalled the previous evening at D's opening price (paper forward-test account).
  2. Value the account at D's close and save a snapshot.
  3. Read the Gravity gear at D's close.
  4. On the first run and on the last trading day of each month: re-rank the candidates by annual revenue growth
     (SEC filings published by D) and pick the faster-growing half.
  5. If the stock list or the gear changed, create orders for the next trading day's open:
     every selected stock gets gear / N of the account, everything else 0.
"""
from __future__ import annotations
import json
from dataclasses import asdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable, Optional

import pandas as pd

from src.orbit import calendar as cal, config, market, sec_revenue, store

WEIGHT_EPS = 0.0025      # skip order changes smaller than 0.25% of the account
MAX_CATCHUP_DAYS = 30


class DataBundle:
    """Prices + gear + lazily fetched SEC revenue facts. Injectable for tests."""

    def __init__(self, prices: dict[str, pd.DataFrame], gear: pd.DataFrame,
                 revenue_loader: Callable[[list[str]], dict[str, pd.DataFrame]] = sec_revenue.fetch_all):
        self.prices = prices
        self.gear = gear
        self._loader = revenue_loader
        self._rev: Optional[dict[str, pd.DataFrame]] = None

    def revenue(self, tickers: list[str]) -> dict[str, pd.DataFrame]:
        if self._rev is None:
            self._rev = self._loader(tickers)
        return self._rev

    @classmethod
    def download(cls, start: date) -> "DataBundle":
        cfg = config.load(); g = cfg["gear"]
        syms = config.candidates() + [cfg["forward_test"]["benchmark"], g["spx_symbol"], g["dxy_symbol"], g["tnx_symbol"]]
        P = market.download(syms, start)
        G = market.gear_series(P[g["spx_symbol"]].close, P[g["dxy_symbol"]].close, P[g["tnx_symbol"]].close)
        return cls(P, G)


def _px(data: DataBundle, t: str, d: pd.Timestamp, field: str) -> Optional[float]:
    p = data.prices.get(t)
    if p is None:
        return None
    if d in p.index:
        return float(p.at[d, field])
    before = p.loc[:d]
    return float(before.close.iloc[-1]) if len(before) else None


def rank(data: DataBundle, d: pd.Timestamp) -> tuple[list[str], list[dict]]:
    cfg = config.load()["selection"]
    tickers = config.candidates()
    rev = data.revenue(tickers)
    rows = []
    for t in tickers:
        p = data.prices.get(t)
        hist = 0 if p is None else int((p.index <= d).sum())
        g = sec_revenue.growth_as_of(rev.get(t), d.date(), cfg["max_fy_age_days"])
        note = None
        if hist < cfg["min_history_days"]:
            note = f"only {hist} days of prices"
        elif g.growth is None:
            note = "no revenue growth in filings"
        rows.append(dict(ticker=t, revenue_growth=g.growth, fy_end=str(g.fy_end) if g.fy_end else None,
                         filed=str(g.filed) if g.filed else None, revenue=g.revenue, prior_revenue=g.prior_revenue,
                         unit=g.unit, eligible=int(note is None), note=note, price_ok=hist >= cfg["min_history_days"]))
    ok = sorted([r for r in rows if r["eligible"]], key=lambda r: -r["revenue_growth"])
    for i, r in enumerate(ok):
        r["rank"] = i + 1
    if len(ok) < cfg["min_ranked_to_rank"]:
        sel = [r["ticker"] for r in rows if r["price_ok"]]
    else:
        n = max(cfg["min_holdings"], int(len(ok) * cfg["hold_fraction"]))
        sel = [r["ticker"] for r in ok[:n]]
    for r in rows:
        r["selected"] = int(r["ticker"] in sel)
        r.pop("price_ok")
    return sel, rows


def _state(db_path):
    cfg = config.load()["forward_test"]
    pos = {r["ticker"]: dict(shares=r["shares"], cost_basis=r["cost_basis"], opened_date=r["opened_date"])
           for r in store.rows("SELECT * FROM orbit_positions", (), db_path)}
    cash = store.get_setting("cash", None, db_path)
    if cash is None:
        cash = float(store.get_setting("start_capital_usd", cfg["start_capital_usd"], db_path))
    return dict(cash=float(cash), positions=pos,
                selection=store.get_setting("selection", None, db_path),
                gear_applied=store.get_setting("gear_applied", None, db_path))


def process_day(d: pd.Timestamp, data: DataBundle, db_path: Optional[Path] = None) -> dict:
    cfgf = config.load()["forward_test"]; cost_rate = float(cfgf["cost_rate"])
    ds = d.date().isoformat()
    st = _state(db_path)
    cash, pos = st["cash"], st["positions"]
    stmts: list[tuple[str, tuple]] = []
    fills = []

    # 1. fill pending orders at today's open (sells first, then buys; buys capped by cash)
    pending = store.rows("SELECT * FROM orbit_signals WHERE status = 'PENDING' AND exec_date <= ? ORDER BY id", (ds,), db_path)
    if pending:
        opens = {s["ticker"]: _px(data, s["ticker"], d, "open") for s in pending}
        for t in pos:
            opens.setdefault(t, _px(data, t, d, "open"))
        eq_open = cash + sum(p["shares"] * (opens.get(t) or 0) for t, p in pos.items())
        orders = []
        for s in pending:
            px = opens.get(s["ticker"])
            if not px:
                stmts.append(("UPDATE orbit_signals SET status = 'SKIPPED' WHERE id = ?", (s["id"],)))
                continue
            cur_val = pos.get(s["ticker"], {}).get("shares", 0.0) * px
            orders.append((s, px, s["target_weight"] * eq_open - cur_val))
        orders.sort(key=lambda o: o[2])            # negative (sells) first
        for s, px, diff in orders:
            t = s["ticker"]
            if abs(diff) < 1e-6 or (diff < 0 and t not in pos):
                stmts.append(("UPDATE orbit_signals SET status = 'FILLED', exec_price = ?, shares = 0, value = 0 WHERE id = ?", (px, s["id"])))
                continue
            if diff > 0:
                diff = min(diff, max(cash / (1 + cost_rate), 0.0))
            sh = diff / px; cost = abs(diff) * cost_rate
            p = pos.setdefault(t, dict(shares=0.0, cost_basis=0.0, opened_date=ds))
            realized = None
            if sh < 0:
                frac = min(1.0, -sh / p["shares"]) if p["shares"] > 0 else 1.0
                basis_out = p["cost_basis"] * frac
                realized = -diff - cost - basis_out
                p["cost_basis"] -= basis_out
            else:
                p["cost_basis"] += diff + cost
            p["shares"] += sh
            cash -= diff + cost
            if p["shares"] <= 1e-9:
                pos.pop(t)
            side = "BUY" if sh > 0 else "SELL"
            stmts.append(("INSERT INTO orbit_trades (trade_date, ticker, side, shares, price, value, cost, signal_id, realized_pnl) "
                          "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (ds, t, side, abs(sh), px, abs(diff), cost, s["id"], realized)))
            stmts.append(("UPDATE orbit_signals SET status = 'FILLED', exec_price = ?, shares = ?, value = ? WHERE id = ?",
                          (px, abs(sh), abs(diff), s["id"])))
            fills.append(dict(ticker=t, side=side, shares=abs(sh), price=px, value=abs(diff)))

    # 2. value the account at the close
    closes = {t: _px(data, t, d, "close") or 0.0 for t in pos}
    hold_val = sum(p["shares"] * closes[t] for t, p in pos.items())
    equity = cash + hold_val
    weights = {t: p["shares"] * closes[t] / equity for t, p in pos.items()} if equity > 0 else {}

    # 3. gear
    gr = market.reading(data.gear, d)

    # 4. selection
    first = st["selection"] is None
    rebalance = first or cal.is_last_trading_day_of_month(d.date())
    selection = st["selection"] or []
    ranking_rows = []
    if rebalance:
        selection, ranking_rows = rank(data, d)
        for r in ranking_rows:
            stmts.append(("INSERT INTO orbit_rankings (rank_date, ticker, revenue_growth, fy_end, filed, revenue, prior_revenue, unit, rank, selected, eligible, note) "
                          "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(rank_date, ticker) DO UPDATE SET "
                          "revenue_growth = excluded.revenue_growth, rank = excluded.rank, selected = excluded.selected, note = excluded.note",
                          (ds, r["ticker"], r["revenue_growth"], r["fy_end"], r["filed"], r["revenue"], r["prior_revenue"],
                           r["unit"], r.get("rank"), r["selected"], r["eligible"], r["note"])))

    # 5. orders for the next open
    signals = []
    gear_changed = st["gear_applied"] is None or abs(gr.gear - float(st["gear_applied"])) > 1e-6
    if rebalance or gear_changed:
        exec_d = cal.next_trading_day(d.date()).isoformat()
        tw = gr.gear / len(selection) if selection else 0.0
        if first:
            reason = "START"
        elif rebalance:
            reason = "MONTHLY_REBALANCE"
        else:
            reason = "GEAR_UP" if gr.gear > float(st["gear_applied"]) else "GEAR_DOWN"
        for t in sorted(set(selection) | set(pos)):
            target = tw if t in selection else 0.0
            prev = weights.get(t, 0.0)
            if abs(target - prev) < WEIGHT_EPS and not (target == 0 and prev > 0):
                continue
            action = "BUY" if prev == 0 else "SELL" if target == 0 else "ADD" if target > prev else "TRIM"
            signals.append(dict(ticker=t, action=action, reason=reason, prev_weight=prev, target_weight=target,
                                gear=gr.gear, signal_price=_px(data, t, d, "close"), exec_date=exec_d))
        for s in signals:
            stmts.append(("INSERT INTO orbit_signals (signal_date, exec_date, ticker, action, reason, prev_weight, target_weight, gear, signal_price) "
                          "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(signal_date, ticker) DO NOTHING",
                          (ds, s["exec_date"], s["ticker"], s["action"], s["reason"], s["prev_weight"], s["target_weight"], s["gear"], s["signal_price"])))
        stmts.append(store.setting_stmt("gear_applied", gr.gear))
    stmts.append(store.setting_stmt("selection", selection))
    stmts.append(store.setting_stmt("cash", cash))
    if first:
        stmts.append(store.setting_stmt("start_date", ds))
        stmts.append(store.setting_stmt("start_capital_usd", float(cfgf["start_capital_usd"])))
        stmts.append(store.setting_stmt("version", config.load()["version"]))

    stmts.append(("DELETE FROM orbit_positions", ()))
    for t, p in pos.items():
        mv = p["shares"] * closes.get(t, 0.0)
        stmts.append(("INSERT INTO orbit_positions (ticker, shares, cost_basis, opened_date, last_price, market_value, weight, price_date) "
                      "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                      (t, p["shares"], p["cost_basis"], p["opened_date"], closes.get(t), mv, mv / equity if equity else 0, ds)))
    bench = config.load()["forward_test"]["benchmark"]
    stmts.append(("INSERT INTO orbit_equity (date, cash, holdings_value, equity, invested_pct, gear, benchmark_close, n_holdings) "
                  "VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(date) DO NOTHING",
                  (ds, cash, hold_val, equity, hold_val / equity if equity else 0, gr.gear, _px(data, bench, d, "close"), len(pos))))
    stmts.append(("INSERT INTO orbit_runs (run_date, gear, spx_ok, dxy_ok, yield_ok, spx, spx_sma, dxy, dxy_sma, tnx, tnx_change, rebalance, selection, equity, signals_count) "
                  "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                  (ds, gr.gear, int(gr.spx_ok), int(gr.dxy_ok), int(gr.yield_ok), gr.spx, gr.spx_sma, gr.dxy, gr.dxy_sma,
                   gr.tnx, gr.tnx_change, int(rebalance), json.dumps(selection), equity, len(signals))))
    store.execute_many(stmts, db_path)
    return dict(date=ds, gear=asdict(gr), rebalance=rebalance, first=first, selection=selection, ranking=ranking_rows,
                signals=signals, fills=fills, equity=equity, cash=cash, invested=hold_val)


def latest_complete_day(index: pd.DatetimeIndex, now: Optional[datetime] = None) -> Optional[pd.Timestamp]:
    now = now or datetime.now(cal.ET)
    days = [d for d in index if cal.is_trading_day(d.date())]
    while days and days[-1].date() >= now.astimezone(cal.ET).date() and not cal.session_closed(days[-1].date(), now):
        days.pop()
    return days[-1] if days else None


def run(db_path: Optional[Path] = None, data: Optional[DataBundle] = None, now: Optional[datetime] = None) -> list[dict]:
    """Process every completed trading day not yet in orbit_runs. Returns one result per processed day."""
    store.init(db_path)
    last = store.one("SELECT MAX(run_date) AS d FROM orbit_runs", (), db_path)
    last = last["d"] if last else None
    if data is None:
        start = (date.fromisoformat(last) if last else date.today()) - timedelta(days=800)
        data = DataBundle.download(start)
    bench = config.load()["forward_test"]["benchmark"]
    D = latest_complete_day(data.prices[bench].index, now)
    if D is None:
        return []
    idx = [d for d in data.prices[bench].index if d <= D and cal.is_trading_day(d.date())]
    todo = [d for d in idx if last is None or d.date().isoformat() > last]
    if last is None:
        todo = todo[-1:]                  # forward test starts at the latest completed close
    todo = todo[-MAX_CATCHUP_DAYS:]
    return [process_day(d, data, db_path) for d in todo]
