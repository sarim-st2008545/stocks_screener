"""Tests for the Orbit engine (no network: synthetic prices, gear and SEC revenue)."""
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.orbit import api, calendar as cal, config, engine, sec_revenue, store


# ---------- calendar ----------
def test_nyse_holidays_2026():
    h = cal.holidays(2026)
    for d in ["2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19",
              "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25"]:
        assert date.fromisoformat(d) in h
    assert cal.next_trading_day(date(2026, 12, 24)) == date(2026, 12, 28)
    assert cal.is_last_trading_day_of_month(date(2026, 12, 31))
    assert cal.is_last_trading_day_of_month(date(2027, 4, 30))
    assert not cal.is_last_trading_day_of_month(date(2026, 12, 30))


def test_session_closed_uses_new_york_close():
    d = date(2026, 12, 8)
    assert not cal.session_closed(d, datetime(2026, 12, 8, 20, 30, tzinfo=cal.ZoneInfo("UTC")))   # 3:30 PM ET
    assert cal.session_closed(d, datetime(2026, 12, 8, 22, 30, tzinfo=cal.ZoneInfo("UTC")))       # 5:30 PM ET


# ---------- SEC revenue ----------
def _facts(rows):
    return pd.DataFrame([(pd.Timestamp(e), v, pd.Timestamp(f), "Revenues", "USD") for e, v, f in rows],
                        columns=["end", "val", "filed", "tag", "unit"])


def test_growth_uses_only_published_filings():
    df = _facts([("2024-12-31", 100, "2025-02-20"), ("2025-12-31", 150, "2026-02-20")])
    assert sec_revenue.growth_as_of(df, date(2026, 1, 31)).growth is None          # FY2025 not filed yet, no FY2023
    g = sec_revenue.growth_as_of(df, date(2026, 3, 1))
    assert g.growth == pytest.approx(0.5) and str(g.fy_end) == "2025-12-31"
    assert sec_revenue.growth_as_of(df, date(2027, 6, 1)).growth is None           # too old (> 470 days)


def test_parse_companyfacts_annual_only():
    js = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [
        {"start": "2025-01-01", "end": "2025-12-31", "val": 10, "filed": "2026-02-01", "form": "10-K"},
        {"start": "2025-07-01", "end": "2025-09-30", "val": 3, "filed": "2025-11-01", "form": "10-Q"}]}}}}}
    df = sec_revenue.annual_revenue_facts(js)
    assert len(df) == 1 and df.val.iloc[0] == 10


# ---------- engine ----------
TICKERS = None


def _bundle(gear_values: pd.Series, days: pd.DatetimeIndex):
    tick = config.candidates()
    prices = {}
    rng = np.random.default_rng(1)
    for i, t in enumerate(tick + ["SPY"]):
        c = 100 * np.cumprod(1 + rng.normal(0.0005, 0.01, len(days)))
        prices[t] = pd.DataFrame(dict(open=c * 0.999, high=c * 1.01, low=c * 0.99, close=c, volume=1e6), index=days)
    G = pd.DataFrame(dict(gear=gear_values.values, spx_ok=True, dxy_ok=True, yield_ok=True, spx=1.0, spx_sma=1.0,
                          dxy=1.0, dxy_sma=1.0, tnx=4.0, tnx_change=0.0), index=days)
    G["spx_ok"] = gear_values.values >= 1 / 3 - 1e-9

    def loader(ts):
        # growth ranks by position in the candidate list: first ticker grows fastest
        return {t: _facts([("2024-12-31", 100, "2025-02-20"), ("2025-12-31", 100 * (1 + 0.5 - 0.02 * k), "2026-02-20")])
                for k, t in enumerate(ts)}
    return engine.DataBundle(prices, G, revenue_loader=loader)


@pytest.fixture
def dbp(tmp_path):
    p = tmp_path / "orbit.db"; store.init(p); return p


def test_engine_start_fill_gear_and_month_end(dbp):
    days = pd.DatetimeIndex([d for d in pd.bdate_range("2025-11-01", "2026-12-31") if cal.is_trading_day(d.date())])
    gear = pd.Series(1.0, index=days)
    gear[days >= pd.Timestamp("2026-12-15")] = 1 / 3
    data = _bundle(gear, days)
    start = [d for d in days if d >= pd.Timestamp("2026-12-09")]
    r0 = engine.process_day(start[0], data, dbp)
    n = len(r0["selection"])
    assert r0["first"] and r0["rebalance"] and n == len(config.candidates()) // 2
    assert r0["selection"][0] == config.candidates()[0]
    assert all(s["action"] == "BUY" and s["target_weight"] == pytest.approx(1 / n) for s in r0["signals"])
    assert r0["signals"][0]["exec_date"] == start[1].date().isoformat()

    r1 = engine.process_day(start[1], data, dbp)          # fills at the open
    assert len(r1["fills"]) == n and not r1["signals"]
    assert 0.98 < r1["invested"] / r1["equity"] <= 1.0
    eq_cost = store.rows("SELECT SUM(cost) AS c FROM orbit_trades", (), dbp)[0]["c"]
    assert eq_cost == pytest.approx(10000 * 0.001, rel=0.02)

    results = {d.date().isoformat(): engine.process_day(d, data, dbp) for d in start[2:]}
    down = results["2026-12-15"]
    assert {s["action"] for s in down["signals"]} == {"TRIM"} and down["signals"][0]["reason"] == "GEAR_DOWN"
    after = results["2026-12-16"]
    assert after["invested"] / after["equity"] == pytest.approx(1 / 3, abs=0.03)
    me = results["2026-12-31"]
    assert me["rebalance"] and not me["first"]
    assert all(s["reason"] == "MONTHLY_REBALANCE" for s in me["signals"])


def test_run_is_idempotent_and_starts_at_latest_close(dbp):
    days = pd.DatetimeIndex([d for d in pd.bdate_range("2025-11-01", "2026-12-08") if cal.is_trading_day(d.date())])
    data = _bundle(pd.Series(2 / 3, index=days), days)
    now = datetime(2026, 12, 8, 23, 0, tzinfo=cal.ZoneInfo("UTC"))
    res = engine.run(dbp, data, now)
    assert [r["date"] for r in res] == ["2026-12-08"]
    assert engine.run(dbp, data, now) == []
    early = datetime(2026, 12, 9, 15, 0, tzinfo=cal.ZoneInfo("UTC"))          # Dec 9 not closed yet
    days2 = days.append(pd.DatetimeIndex([pd.Timestamp("2026-12-09")]))
    data2 = _bundle(pd.Series(2 / 3, index=days2), days2)
    assert engine.run(dbp, data2, early) == []


def test_api_summary_and_rankings(dbp):
    days = pd.DatetimeIndex([d for d in pd.bdate_range("2025-11-01", "2026-12-10") if cal.is_trading_day(d.date())])
    data = _bundle(pd.Series(1.0, index=days), days)
    for d in days[-3:]:
        engine.process_day(d, data, dbp)
    s = api.summary(dbp)
    assert s["started"] == days[-3].date().isoformat() and s["account"]["days"] == 3
    assert len(s["positions"]) == len(s["selection"])
    rk = api.rankings(dbp)
    assert rk["rows"][0]["rank"] == 1 and rk["rows"][0]["selected"] == 1
    assert api.signals(db_path=dbp) and api.trades(db_path=dbp)


def test_config_on_ticker_is_a_string():
    assert "ON" in config.candidates() and all(isinstance(t, str) for t in config.candidates())


def test_portal_routes(tmp_path, monkeypatch):
    import json
    from io import BytesIO
    from unittest.mock import MagicMock
    from src import db
    from src.portal_server import PortalRequestHandler
    monkeypatch.setattr(db, "SQLITE_PATH", tmp_path / "p.db")
    monkeypatch.setattr(db, "DATABASE_URL", "")

    class H(PortalRequestHandler):
        def __init__(self, path):
            self.rfile = BytesIO(b""); self.wfile = BytesIO(); self.path = path; self.command = "GET"
            self.request_version = "HTTP/1.1"; self.headers = {}; self.server = MagicMock(); self.client_address = ("x", 0)
            self.do_GET()
        def send_response(self, code, message=None): self.code = code
        def send_header(self, *a): pass
        def end_headers(self): pass

    h = H("/api/orbit/summary")
    body = json.loads(h.wfile.getvalue())
    assert h.code == 200 and body["strategy"] == "Orbit" and body["last_run"] is None
    h = H("/")
    assert b"Orbit" in h.wfile.getvalue()
    h = H("/legacy")
    assert b"Legacy view" in h.wfile.getvalue()


def test_numpy_params_become_plain_python():
    vals = [store._plain(np.float64(1.5)), store._plain(np.bool_(True)), store._plain(np.int64(3)), store._plain("x"), store._plain(None)]
    assert vals == [1.5, True, 3, "x", None]
    assert [type(v) for v in vals[:3]] == [float, bool, int]
