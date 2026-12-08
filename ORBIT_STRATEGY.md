# ORBIT: chip growth leaders with the Gravity safety gear

**Status (Dec 9, 2026):** the strategy is finalized (v1.1) and in its **live forward test**. It is the only strategy the AuraQuant portal and the Telegram bot run. Universe and Galaxy are paused; their code and docs are kept.

This file is the single source of truth for Orbit. A new person or AI session should be able to pick up the work from this file alone.

---

## 1. Orbit in one paragraph

Orbit owns the fastest-growing chip companies and changes how much of the account is in them depending on the macro weather.
- **Which stocks:** once a month, it ranks the chip stocks by how fast their yearly revenue is growing, using SEC filings. It holds the faster-growing half in equal amounts.
- **How much is invested:** every day, the **Gravity gear** sets the share of the account in stocks to 0%, 33%, 67% or 100%. It is built from three macro checks: the S&P 500 trend, the US dollar trend, and shocks in the 10-year bond yield. The rest sits in cash.

It is long-only, uses no margin, and never shorts (a halal requirement). It is a fundamental stock-picker plus a macro safety switch. It uses no chart patterns on individual stocks, because our research found those had no edge (section 8).

Goal set by the owner: grow money with compounding, **"earn safely"**, ride the AI and chip boom, and step aside in bear markets. Target from the research: about 25% a year in good conditions. The cautious expectation is 18 to 21% a year, with a worst drop of about -35%.

---

## 2. The rules (v1.1)

### 2.1 Candidates

These are the stocks Orbit can choose from. The list lives in `config/orbit.yaml`.

**S&P 500 members whose SEC industry code (SIC) is one of:**
- 3674 semiconductors
- 3559 chip equipment
- 3825 electronic test
- 3827 optical inspection

As of Dec 2026 that is 21 stocks: ADI, AMAT, AMD, AVGO, COHR, FSLR, INTC, KLAC, LRCX, MCHP, MPWR, MRVL, MU, NVDA, NXPI, ON, Q, SWKS, TER, TXN, VLTO.

These codes also pull in a few non-classic chip names: First Solar (solar cells), Coherent (lasers), Veralto and Qnity. That is intentional. The rule is mechanical, so there is no hand-picking and no hindsight.

**The big foreign chip makers listed in the US:** TSM, ASML and ARM. They were added in v1.1 by the owner's decision on Dec 7, 2026. They are not in the S&P 500, but they matter in any chip boom.

**Eligibility:** a candidate is only ranked once it has at least about 1 year of daily prices (261 bars) and two fiscal years of revenue in its filings.

**Keeping the list current:** S&P announces index changes about quarterly. When a chip company is added to or removed from the S&P 500, edit `config/orbit.yaml` (section 10.3).

### 2.2 Ranking: what to own

When the ranking runs:
- On the **last trading day of each month**, after the close.
- Also on the very first run of the forward test.

How it works:
1. For each candidate, take **revenue growth = the latest fiscal year's revenue vs the fiscal year before.** Only filings already published on or before that day count, so there is no look-ahead.
2. The latest fiscal year must have ended within 470 days.
3. Rank by growth. Hold the **top half**, rounded down, with a minimum of 2. If fewer than 4 candidates have growth figures, hold all candidates.
4. Give each held stock an **equal weight**. The weights drift with prices during the month. Each month-end rebalance resets them to equal.

Revenue sources:
- US filers: 10-K XBRL facts.
- Foreign filers: 20-F XBRL facts, in their own currency. The ratio is all that matters, so currency doesn't affect growth.
- TSM's FY2025 annual revenue was missing from SEC XBRL data, so it is supplied from its 20-F under `revenue_overrides` in `config/orbit.yaml`.

### 2.3 Gravity gear: how much to own

Every trading day at the close, three checks each add one-third:

| Check | Data | "Yes" when |
|---|---|---|
| Stock market trend | S&P 500 index (`^GSPC`) | close is above its 200-day simple average |
| Dollar | US dollar index (`DX-Y.NYB`) | close is below its 200-day simple average |
| No rate shock | 10-year Treasury yield (`^TNX`, in %) | yield is not up more than 0.30 percentage points over 20 trading days |

The gear is the number of "yes" checks ÷ 3, so 0, 1/3, 2/3 or 1. **Invested share of the account = gear.** Each held stock gets gear ÷ N of the account. The rest sits in cash, which earns 0% (halal).

When the gear changes, all holdings are scaled up or down together. This happens about twice a month on average.

### 2.4 Timing and orders

- All decisions use the **official 4:00 PM New York close**: regular-session daily bars from Yahoo.
- Orders are filled at the **next regular-session open** (9:30 AM New York).
- New orders are created only when the list changes (monthly) or the gear changes.
  - Orders that would move a weight by less than 0.25% of the account are skipped.
  - Sells are done before buys.
- Costs: 0.10% of every dollar traded.

**Extended hours (Dec 2026).** Nasdaq launched 23-hour weekday trading on Dec 6, 2026 (sessions 9 PM to 8 PM New York, Sunday night to Friday). NYSE Arca has a similar plan. This is **23/5, not 23/7**: there is still no weekend trading. The regular 9:30 AM to 4:00 PM session, its opening and closing auctions, and the daily bars Orbit uses are unchanged. Orbit ignores overnight prices on purpose: thin overnight liquidity gives worse fills, and the backtest used regular-session data.

---

## 3. Backtest results

Test details:
- Period: Jan 2012 to Dec 4, 2026.
- Point-in-time S&P 500 membership.
- Fundamentals only from filings already published.
- 0.10% costs; cash at 0%.
- Monthly rebalance with weight drift; daily gear.

| | Per year | Worst drop | Losing years | Worst year | $1,000 grew to |
|---|---|---|---|---|---|
| **Orbit v1.1** (with TSM/ASML/ARM) | **24.3%** | **-33.6%** | 3 of 15 | -16.4% (2018) | **$25,700** |
| Orbit v1.0 (S&P chips only) | 24.7% | -34.5% | 3 | -16.8% | $27,000 |
| Same stocks, no gear (always 100% invested) | 29.3% | -45.4% | 3 | -28.1% | $46,500 |
| Hold SOXX (chip ETF) | 25.4% | -45.8% | 3 | -35.1% | $29,400 |
| Hold QQQ | 18.9% | -35.1% | 2 | -32.6% | $13,300 |
| Hold SPY | 14.4% | -33.7% | 2 | -18.2% | $7,500 |

**Orbit v1.1, year by year:**

| Year | Return | Year | Return | Year | Return |
|---|---|---|---|---|---|
| 2012 | +7.3% | 2017 | +39.7% | 2022 | -1.0% |
| 2013 | +34.7% | 2018 | -16.4% | 2023 | +29.7% |
| 2014 | +30.7% | 2019 | +50.2% | 2024 | +8.6% |
| 2015 | -9.0% | 2020 | +47.5% | 2025 | +64.2% |
| 2016 | +32.0% | 2021 | +43.9% | 2026 (to Dec 4) | +33.1% |

**What the gear does.** It gives up about 5 points a year of return to cut the worst drop from -45% to -34%. In the 2022 bear market, the same stocks fell about 40% while Orbit lost about 1%. The gear is **late in fast V-shaped rebounds** and only softens sudden crashes (COVID 2020, April 2025), because it reacts to 200-day trends.

**How returns are measured.** One paper account, valued every day at the close, with all gains and losses compounding. The yearly figure is CAGR = (end ÷ start)^(1 ÷ years) − 1. The worst drop is the largest fall from any previous peak of that daily account value.

---

## 4. How much to trust it (robustness)

**Monte Carlo, 10,000 reshuffled 15-year histories.** Orbit's real months were drawn in random order:

| | 5% (bad luck) | Median | 95% (good luck) |
|---|---|---|---|
| Return per year | 13.8% | 24.7% | 36.7% |
| Worst drop | -47.6% | -32.7% | -24.0% |

Other results from the same simulation:
- No history lost money over 15 years.
- 17% of histories had a drop worse than -40%. 3% had one worse than -50%.
- After any single year, there is a 15% chance of being below the starting value. After 3 years it is 3.5%, after 5 years 1%.
- What $1,000 becomes after 1 year: median $1,248 (90% range $884 to $1,799).

**Warning signs. The "true" edge is probably lower than 24%:**
- Ranking by trailing-12-month (quarterly) revenue instead of annual revenue gives only **18.1%** a year.
- Holding a **random** half of the same candidates, with the same gear, gives a median of **18.3%** (500 runs). Orbit's annual ranking beat all 500 random runs, but the quarterly ranking did not beat random.
- Sloppy execution gives a median of **19.5%**. That means a 1 to 5 day delay on the gear, costs up to 5×, and skipping 1 in 5 chosen stocks.

**Conclusion.** The solid part is **chips plus the Gravity gear**: every variant earned 18 to 25% a year with about a -34% worst drop. Whether ranking by revenue growth adds the extra points is **unproven**. The forward test should show it.

**Plan on 18 to 21% a year and a -35% to -40% worst drop.**

Remaining hindsight: we chose the chip sector in 2026, already knowing it boomed.

---

## 5. Additions tested (Dec 7, 2026)

**TSM, ASML, ARM.** Return was neutral: 24.3 to 24.5% a year, against 24.7% without them. The owner decided to keep them, so they are in v1.1.

**Growth software, the "ZETA-type" idea.** Tested on S&P 500 software, internet and IT stocks with the same rules:

| Version | Per year | Worst drop |
|---|---|---|
| Software alone | 12.1% | -28% |
| Chips and software ranked together | 16.7% | -23% |
| Half Orbit, half software | 18.8% | -24% |

The decision was not to add software.

**Small and mid caps outside the S&P (ZETA itself).** These can't be tested fairly with free data. Yahoo has no prices for companies that failed or were delisted, so a backtest would only see the survivors. ZETA itself fell about 70% at its worst since its 2021 listing. This is parked as a possible separate satellite strategy.

---

## 6. Forward-test protocol

- **Start:** the first daily run after this code is deployed. The paper account starts at **$10,000** (`config/orbit.yaml → forward_test.start_capital_usd`) and buys the current list at the current gear at the next open.
- **What is recorded** (database tables in section 9.2):
  - every signal and every fill;
  - the daily account value with SPY alongside;
  - the gear and its three inputs each day;
  - every monthly ranking.
- **Do not change the rules during the test.** If a change is unavoidable, such as an index-membership update or a data fix, bump `version` in `config/orbit.yaml` and note it in section 11.
- **Reviews:**
  - **Monthly:** check that the orders matched the rules and the fills look right.
  - **At 6 and 12 months:** compare the account with the Monte Carlo bands. For 1 year, the 5 to 95% band runs from -12% to +80%, with a median of +25%. Also compare with SPY and SOXX over the same days.
  - A result below the 5% band, or orders that don't match the rules, means stop and investigate.
- **Real money:** the owner can mirror the Telegram orders manually. The paper account is the official record.

---

## 7. Daily operation (what happens automatically)

1. **GitHub Actions** (`.github/workflows/daily_market_scanner.yml`) runs `python -m src.orbit.run` Monday to Friday at **22:30 UTC**. That is 5:30 PM New York in winter and 6:30 PM in summer: always after the close, in both seasons.
   - A safety rerun happens at 01:30 UTC.
   - The job is idempotent: a close that was already processed is skipped. Missed days, up to 30, are caught up in order.
   - The old 20:30 UTC run fell **before** the close in winter, because daylight saving time ends.
2. **The engine** (`src/orbit/engine.py`) does the following for each completed trading day:
   - fills yesterday's orders at today's open;
   - values the account at the close;
   - reads the gear;
   - re-ranks on month-end;
   - writes orders for the next open.
3. **Telegram** (`src/orbit/notify.py`) sends a message only when there are orders, or on a month-end. The message lists BUY/ADD/TRIM/SELL with the target % of the account, the gear with its three checks, the holdings with their revenue growth, and the paper account value. A failed run sends a warning.
4. **The portal** (Render, `src/portal_server.py`) shows Orbit at `/`, read from the same database:
   - an overview with the account against SPY, the gear, pending orders and holdings;
   - the signal history;
   - the fills;
   - the latest ranking;
   - the rules.
   
   The old Universe/Galaxy portal is at `/legacy`.

To run it manually: GitHub → Actions → "Orbit Daily Run & Telegram Signals" → Run workflow. Or send `POST /api/orbit/run` to the portal (add `{"notify": true}` to also send Telegram).

---

## 8. Research history: why Orbit (Nov to Dec 2026)

Everything below was tested on point-in-time data, with costs, as compounding portfolios. Full write-ups were in the project workspace. The Orbit scripts and results are copied in `research/orbit/`.

1. **Universe (41 AI/semis stocks, swing rules).** Live signals Sep to Oct 2026 had a 17% win rate and a profit factor of 0.31. Backtest: 19 to 29% a year, **but the profit came from the hindsight-picked 41-stock list**. On a fair 2015 Nasdaq-100 list the same rules made 7 to 9% a year, against 17% for QQQ. Simply holding the 41 made 34% a year (hindsight).
2. **Galaxy (mean reversion).** It almost never fired live (a hidden risk-reward gate). Its edge was thin before 2024. Parked.
3. **Gravity gear (macro).** Out of many macro signals, three were consistent from 1990 to 2007 and from 2008 to 2026: the S&P trend, a weak dollar, and no yield shock. On QQQ the gear gave 15.2% a year and a -20.5% worst drop, against 17.6% and -35% for holding. It protects in slow bear markets.
4. **Stock selection on a halal S&P list.** Quality, momentum and low-volatility factors gave 11 to 14% a year with no edge. Concentrated momentum gave 22% a year but a -56% worst drop.
5. **Entry triggers in the AI sector, including the owner's breakout screener.** No price trigger beat simply holding. **Revenue growth was the only fundamental that helped in every period.**
6. **Safety exits on chips.** Chart-based exits (moving averages, trailing stops) cost 9 to 14 points a year. The Gravity gear was the only overlay that cut the drop without wrecking returns. That combination became Orbit.
7. **MACD, SMA, EMA, golden-cross and volume signals on all S&P 500 stocks since 2010.** None beat holding. Sector rotation by momentum or macro didn't either.
8. **Fundamentals, earnings drift, 13F "smart money", and supply-chain lead-lag (NVDA → TSM etc.).** No standalone edge; only small tilts.
9. **A third-party signal service's public record (Dec 7).** It lost money in the visible window, and 7 of its "wins" were simulation errors. Rebuilt and backtested, its rules made -4% a year long+short, or 4.9% long-only, against 13.8% for SPY.

**Lesson:** prediction from price patterns failed every time. What worked was **owning a strong, growing sector, ranked by real business growth, and stepping aside when the macro turns**.

---

## 9. Implementation map

### 9.1 Code

| Path | Purpose |
|---|---|
| `config/orbit.yaml` | candidates, selection settings, revenue overrides, gear settings, start capital, costs |
| `src/orbit/config.py` | loads the yaml |
| `src/orbit/calendar.py` | NYSE holidays, next trading day, month-end check, "has the 4 PM close happened" |
| `src/orbit/sec_revenue.py` | SEC company facts → point-in-time annual revenue growth |
| `src/orbit/market.py` | Yahoo daily prices; Gravity gear series |
| `src/orbit/engine.py` | the daily engine (fills, valuation, gear, ranking, orders); idempotent `run()` |
| `src/orbit/store.py` | Orbit database tables and helpers (Neon Postgres in production, SQLite locally) |
| `src/orbit/notify.py` | Telegram messages (reuses `src/notifier.py`) |
| `src/orbit/run.py` | command line: `python -m src.orbit.run [--no-notify] [--db PATH]` |
| `src/orbit/api.py` | data for the portal |
| `src/portal/orbit.html` | the Orbit portal page (served at `/`) |
| `src/portal_server.py` | routes `/api/orbit/*`, `/` → Orbit, `/legacy` → old page |
| `tests/test_orbit.py` | calendar, revenue, engine, API and route tests (no network) |
| `research/orbit/` | snapshot of the research scripts and results |

### 9.2 Database tables (new; the old tables are untouched)

| Table | One row per | Main columns |
|---|---|---|
| `orbit_settings` | key | `cash`, `selection` (current list), `gear_applied`, `start_date`, `start_capital_usd`, `version` |
| `orbit_runs` | processed trading day | gear and its 3 inputs, whether it rebalanced, the selection, account value, number of signals |
| `orbit_rankings` | ranking date × candidate | revenue growth, fiscal year end, filing date, rank, selected, note (why not eligible) |
| `orbit_signals` | signal date × stock | action BUY/ADD/TRIM/SELL; reason START/MONTHLY_REBALANCE/GEAR_UP/GEAR_DOWN; weight before → target; fill date, price, status |
| `orbit_trades` | fill | date, side, shares, price, value, cost, realized P&L, signal id |
| `orbit_positions` | current holding | shares, cost basis, last close, market value, weight |
| `orbit_equity` | trading day | cash, holdings value, account value, invested %, gear, SPY close |

To restart the forward test from zero, delete all rows from the seven `orbit_*` tables. Do this only with the owner's approval: it erases the record.

### 9.3 Environment and secrets

- `DATABASE_URL`: the Neon connection string. It is a GitHub secret and a Render environment variable. **Never** commit it or write it in docs.
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`: GitHub secrets. If they are unset, the defaults in `src/notifier.py` are used (see known issues).
- `SEC_USER_AGENT` (optional): SEC asks for "name email". It defaults to a generic research string.
- Local runs without `DATABASE_URL` use SQLite at `data/records.db`.

---

## 10. Maintenance

1. **Monthly:** glance at the month-end Telegram message and the portal Ranking tab. Each candidate's note says why it was skipped, if it was (for example, a new listing).
2. **When S&P changes the index:** if a company with SIC 3674, 3559, 3825 or 3827 joins or leaves the S&P 500, edit `candidates.sp500_chips`. For a new name, check its SIC at `https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=<ticker>`.
   - Checked: the Sep 4, 2026 and Dec 4, 2026 S&P announcements added and removed no chip companies.
3. **When a foreign filer's annual revenue is missing from SEC XBRL:** add it under `revenue_overrides`, with the filing date of the 20-F.
4. **If Yahoo symbols break** (for example `DX-Y.NYB`): change them in `gear:` in the yaml.

---

## 11. Version log

- **v1.0 (Dec 3 to 7, 2026):** S&P 500 chips, faster-growing half by annual revenue, plus the Gravity gear. Parked, then finalized.
  - Fixed a quirk where a company with one annual report in 12 months showed 0% growth (AVGO).
  - Backtest: 24.7% a year, -34.5% worst drop.
- **v1.1 (Dec 7, 2026):** added TSM, ASML and ARM. Backtest: 24.3% a year, -33.6% worst drop.
- **Live implementation (Dec 9, 2026):** `src/orbit/`, the portal and Telegram switched to Orbit, and the forward test started. A replay of 2025 to 2026 through the live engine matched the research backtest (2025: +67% live engine vs +64% research). The small gap comes from filling at the next open instead of the same close.

---

## 12. Known issues and ideas

- **Security (deferred by owner):** the Telegram bot token is still hardcoded in `src/notifier.py` in a **public** repo, and the portal has no login (the old trade edit and delete endpoints are open). Recommended: rotate the bot token, store it only as a secret, and add basic auth to the portal.
- **Qnity (Q)** spun off from DuPont in Nov 2025. It is ranked now (revenue +9.7%) but isn't held.
- **Market-cap floor:** the research required at least $1B. The live list skips this check because all current candidates are far above it. Add the check if small names are ever added.
- **Pre-existing test failures:** 9 tests in `tests/test_portal.py` fail because their fixture patches `records.DB_PATH`, which no longer exists. These are legacy portal tests, unrelated to Orbit.

**Ideas for later:**
- A weekly Telegram summary.
- Monthly cash deposits in the paper account.
- An automatic check of S&P membership changes.
- A separate satellite strategy for small and mid-cap growth stocks.
- A rebuild of Galaxy.
