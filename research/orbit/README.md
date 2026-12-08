# Orbit research code (snapshot, Dec 7 2026)

Copied from the research workspace so the backtest can be reproduced if that workspace is lost.
These scripts were written for a scratch environment: they read/write `/tmp/claude-0/...` (temporary data) and
import each other from `/mnt/project-files/...`. To re-run, either recreate those folders or change the paths at the
top of each script.

Order:
1. `lib/fetch_prices.py`, `lib/fetch_raw.py` (Yahoo prices for every S&P 500 member since 2009, needs
   `sp500_hist.csv` from github.com/fja05680/sp500 in `/tmp/claude-0/l2/raw/`), `lib/universe.py` (point-in-time membership),
   `lib/fetch_sec.py` (SEC company facts), `lib/fundamentals.py`.
2. `refresh.py` (latest SEC filings, prices, macro for the gear).
3. `orbit.py` (rules + backtest engine), `finalize.py`, `additions/foreign_chips.py`, `finalize_v11.py` (v1.1 with TSM/ASML/ARM).
4. `montecarlo.py` (bootstrap, sloppy execution, random-half luck test).

Results: `RESULTS.md`, `additions/RESULTS.md`, `orbit_summary.csv`, `orbit_equity.csv` (v1.1 daily equity, $1 start in 2012),
`monthly_rankings.csv` (every month-end's candidates, revenue growth and picks).
The live implementation is `src/orbit/` (it re-implements the same rules without these scratch dependencies).
