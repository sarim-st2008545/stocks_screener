"""Point-in-time annual revenue growth from SEC XBRL company facts (10-K, 20-F, 40-F).
Growth on date d = revenue of the latest fiscal year filed on or before d vs the fiscal year before it.
Only filings already published by d are used (no look-ahead). Same rule as the research backtest."""
from __future__ import annotations
import os
import time
from dataclasses import dataclass
from datetime import date
from typing import Optional

import pandas as pd
import requests

from src.orbit import config

# SEC asks for "Company name contact-email". Set SEC_USER_AGENT (e.g. as a GitHub secret) to use a real contact.
UA = os.environ.get("SEC_USER_AGENT") or "AuraQuant-research research@example.com"
HEADERS = {"User-Agent": UA, "Accept-Encoding": "gzip, deflate"}
REVENUE_TAGS = [
    ("us-gaap", "Revenues"),
    ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"),
    ("us-gaap", "SalesRevenueNet"),
    ("us-gaap", "RevenueFromContractWithCustomerIncludingAssessedTax"),
    ("us-gaap", "SalesRevenueGoodsNet"),
    ("ifrs-full", "Revenue"),
]
ANNUAL_FORMS = ("10-K", "10-K/A", "10-KT", "20-F", "20-F/A", "40-F", "40-F/A")
_last_call = [0.0]


def _get(url: str) -> Optional[dict]:
    for attempt in range(4):
        wait = 0.15 - (time.time() - _last_call[0])      # stay well under SEC's 10 requests/second
        if wait > 0:
            time.sleep(wait)
        _last_call[0] = time.time()
        try:
            r = requests.get(url, headers=HEADERS, timeout=60)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 404:
                return None
        except requests.RequestException:
            pass
        time.sleep(2 * (attempt + 1))
    return None


def cik_map() -> dict[str, int]:
    js = _get("https://www.sec.gov/files/company_tickers.json") or {}
    return {v["ticker"].upper(): int(v["cik_str"]) for v in js.values()}


def annual_revenue_facts(companyfacts: dict) -> pd.DataFrame:
    """Rows (end, val, filed, tag, unit) for ~12-month revenue periods reported in annual filings."""
    rows = []
    facts = companyfacts.get("facts", {})
    for tax, tag in REVENUE_TAGS:
        units = facts.get(tax, {}).get(tag, {}).get("units", {})
        for unit, vals in units.items():
            for v in vals:
                if not v.get("start") or v.get("form") not in ANNUAL_FORMS:
                    continue
                dur = (pd.Timestamp(v["end"]) - pd.Timestamp(v["start"])).days
                if 350 <= dur <= 380:
                    rows.append((pd.Timestamp(v["end"]), float(v["val"]), pd.Timestamp(v["filed"]), tag, unit))
    return pd.DataFrame(rows, columns=["end", "val", "filed", "tag", "unit"])


def with_overrides(ticker: str, df: pd.DataFrame) -> pd.DataFrame:
    ov = config.load().get("revenue_overrides", {}).get(ticker, [])
    if not ov:
        return df
    extra = pd.DataFrame([(pd.Timestamp(o["fy_end"]), float(o["value"]), pd.Timestamp(o["filed"]), "override", o.get("unit", "USD")) for o in ov],
                         columns=["end", "val", "filed", "tag", "unit"])
    return pd.concat([df, extra], ignore_index=True)


@dataclass
class Growth:
    growth: Optional[float]
    fy_end: Optional[date]
    filed: Optional[date]
    revenue: Optional[float]
    prior_revenue: Optional[float]
    unit: Optional[str]


def growth_as_of(df: pd.DataFrame, d: date, max_age_days: int = 470) -> Growth:
    none = Growth(None, None, None, None, None, None)
    if df is None or df.empty:
        return none
    d = pd.Timestamp(d)
    k = df[df.filed <= d]
    if k.empty:
        return none
    # use the currency the company reports in most
    unit = k.unit.value_counts().index[0]
    k = k[k.unit == unit]
    # value per fiscal year end: latest filing per tag, then the largest across tags (total revenue)
    per = k.sort_values("filed").groupby(["end", "tag"]).agg(val=("val", "last"), filed=("filed", "last")).reset_index()
    fy = per.groupby("end").agg(val=("val", "max"), filed=("filed", "min")).sort_index()
    end = fy.index.max()
    if (d - end).days > max_age_days:
        return none
    prev = fy[(fy.index < end) & ((end - fy.index).days.isin(range(354, 375)))]
    if prev.empty:
        return Growth(None, end.date(), fy.loc[end, "filed"].date(), fy.loc[end, "val"], None, unit)
    a1 = fy.loc[end, "val"]; a0 = prev.val.iloc[-1]
    g = a1 / a0 - 1 if a0 > 0 else None
    return Growth(g, end.date(), fy.loc[end, "filed"].date(), a1, a0, unit)


def fetch_all(tickers: list[str]) -> dict[str, pd.DataFrame]:
    """Download company facts for each ticker; returns ticker -> annual revenue facts (with overrides)."""
    cmap = cik_map()
    out = {}
    for t in tickers:
        cik = cmap.get(t.replace(".", "-").upper())
        df = pd.DataFrame(columns=["end", "val", "filed", "tag", "unit"])
        if cik:
            js = _get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
            if js:
                df = annual_revenue_facts(js)
        out[t] = with_overrides(t, df)
    return out
