"""Daily prices (regular session, Yahoo) and the Gravity macro gear."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

from src.orbit import config


def download(tickers: list[str], start: date, end: date | None = None) -> dict[str, pd.DataFrame]:
    """ticker -> DataFrame(open, high, low, close, volume), split- and dividend-adjusted, indexed by date."""
    import yfinance as yf
    end = end or (date.today() + timedelta(days=1))
    raw = yf.download(tickers, start=start.isoformat(), end=end.isoformat(), auto_adjust=True,
                      group_by="ticker", progress=False, threads=True)
    out = {}
    for t in tickers:
        try:
            d = raw[t] if isinstance(raw.columns, pd.MultiIndex) else raw
        except KeyError:
            continue
        d = d.dropna(how="all")
        if d.empty:
            continue
        d = d.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]]
        d.index = pd.to_datetime(d.index).tz_localize(None).normalize()
        out[t] = d[d.close > 0]
    return out


@dataclass
class GearReading:
    gear: float
    spx_ok: bool
    dxy_ok: bool
    yield_ok: bool
    spx: float
    spx_sma: float
    dxy: float
    dxy_sma: float
    tnx: float
    tnx_change: float


def gear_series(spx: pd.Series, dxy: pd.Series, tnx: pd.Series) -> pd.DataFrame:
    """Daily gear = 1/3 x (S&P 500 > 200d SMA) + 1/3 x (dollar < 200d SMA) + 1/3 x (10y yield not up > 0.30 pts in 20d)."""
    g = config.load()["gear"]
    n, w, jump = g["sma_days"], g["yield_window_days"], g["yield_jump_points"]
    X = pd.concat([spx.rename("spx"), dxy.rename("dxy"), tnx.rename("tnx")], axis=1).sort_index()
    X = X[X.spx.notna()].ffill(limit=3)
    if X.tnx.dropna().median() > 20:          # some feeds quote ^TNX x10
        X["tnx"] = X.tnx / 10
    X["spx_sma"] = X.spx.rolling(n).mean()
    X["dxy_sma"] = X.dxy.rolling(n).mean()
    X["tnx_change"] = X.tnx - X.tnx.shift(w)
    X["spx_ok"] = X.spx > X.spx_sma
    X["dxy_ok"] = X.dxy < X.dxy_sma
    X["yield_ok"] = X.tnx_change < jump
    X["gear"] = (X.spx_ok.astype(float) + X.dxy_ok.astype(float) + X.yield_ok.astype(float)) / 3
    return X.dropna(subset=["spx_sma", "dxy_sma", "tnx_change"])


def reading(G: pd.DataFrame, d: pd.Timestamp) -> GearReading:
    r = G.loc[:d].iloc[-1]
    return GearReading(round(float(r.gear), 4), bool(r.spx_ok), bool(r.dxy_ok), bool(r.yield_ok), float(r.spx), float(r.spx_sma),
                       float(r.dxy), float(r.dxy_sma), float(r.tnx), float(r.tnx_change))
