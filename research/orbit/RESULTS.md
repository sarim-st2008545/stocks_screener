# Orbit: refreshed list, final rules, Monte Carlo (Dec 7, 2026)

## Bottom line

- **Orbit backtest, 2012 to Dec 4, 2026: 24.7% a year, -34.5% worst drop.**
  - $1,000 grows to about $27,000.
  - It lost money in 3 of 15 years. The worst year was 2018 (-16.8%).
  - Over the same period, SPY made 14.4% a year (-34% worst drop), QQQ 18.9% (-35%) and SOXX 25.4% (-46%).
- **The Monte Carlo says the sequence of good and bad months is not the risk.** Across 10,000 reshuffled 15-year histories:
  - The middle result is 24.7% a year, and 90% of results fall between 14% and 37%.
  - Not one ended a 15-year run losing money.
  - But 1 in 6 histories had a fall worse than -40%.
  - After any single year, there is a 15% chance of being down.
- **The real risk is that 24.7% is the optimistic end.** Three checks point to roughly 18 to 21% as the more cautious expectation:
  1. Ranking by the newest quarterly revenue, instead of the last annual report, gives only **18.1%**.
  2. Holding a random half of the same chip stocks, with the same gear, gives a median of **18.3%**. Orbit's annual ranking beat all 500 random runs, but the quarterly ranking did not beat random at all.
  3. Sloppy execution gives a median of **19.5%**. That means up to 5 days of delay on the gear, costs up to 5×, and missing 1 in 5 of the chosen stocks.
- **What looks solid:** chips plus the Gravity gear. Every version lands at 18 to 25% a year with a -33 to -35% worst drop, against -45% or worse without the gear.
- **What is less certain:** whether ranking by revenue growth adds the extra 5 to 6 points, or whether that came from one lucky way of measuring it.

## 1. Today's Orbit list (ranked on filings published up to Dec 7)

| Rank | Stock | Revenue growth (last fiscal year) | Held |
|---|---|---|---|
| 1 | MU | +256% | Yes |
| 2 | NVDA | +65% | Yes |
| 3 | MRVL | +42% | Yes |
| 4 | ADI | +38% | Yes (new, after its Nov 24 annual report) |
| 5 | AMD | +34% | Yes |
| 6 | MPWR | +26% | Yes |
| 7 | LRCX | +26% | Yes |
| 8 | FSLR | +24% | Yes |
| 9 | AVGO | +24% | Yes |
| 10 | COHR | +23% | Yes |
| 11 | TER | +13% | No |
| 12 | TXN | +13% | No |
| 13 | KLAC | +12% | No (dropped from the July list) |
| 14 | MCHP | +7% | No |
| 15 | VLTO | +6% | No |
| 16 | AMAT | +4% | No |
| 17 | INTC | -0.5% | No |
| 18 | NXPI | -3% | No |
| 19 | SWKS | -3% | No |
| 20 | ON | -15% | No |

- **Gravity gear on Dec 4: 1/3.** The S&P 500 (7,297) is below its 200-day average (7,367), and the dollar (104.9) is above its 200-day (100.3). Only the yield check passes: the 10-year is up 0.19 points in 20 days, under the 0.30 limit. So Orbit would hold about one-third in these 10 stocks (about 3.3% each) and two-thirds in cash. The gear was at 2/3 from Dec 1 to Dec 3.
- **Membership:** the S&P 500 changes announced on Sep 4 and Dec 4, 2026 add and remove no chip companies, so the list of candidates is current.

## 2. Final rules

1. **Candidates:** each month-end, take the S&P 500 members on that date whose SEC industry code is semiconductors, chip equipment, electronic test or optical inspection. Market cap must be at least $1B, with at least 1 year of trading history.
2. **Ranking:** rank them by revenue growth, comparing the latest fiscal year with the year before. Only use reports already filed by that date. Hold the top half, in equal amounts, and let the weights drift until the next month-end.
3. **Gravity gear:** adjust the invested share daily, one-third for each condition that holds:
   - S&P 500 above its 200-day average.
   - Dollar index below its 200-day average.
   - 10-year yield not up more than 0.30 points in 20 days.
   
   The rest sits in cash at 0%.
4. **Costs:** 0.1% on every dollar bought or sold.

**One fix since Dec 3.** When a company had filed only one annual report in the past 12 months, the old code compared it with itself and showed 0% growth. AVGO currently showed 0% instead of +24% because of this. Fixing it moved the result from 24.6% to 24.7% a year.

## 3. Year by year ($1,000 start)

| Year | Return | $1,000 becomes |
|---|---|---|
| 2012 | +6.3% | $1,063 |
| 2013 | +38.6% | $1,473 |
| 2014 | +27.3% | $1,875 |
| 2015 | -8.5% | $1,716 |
| 2016 | +39.3% | $2,390 |
| 2017 | +38.6% | $3,313 |
| 2018 | -16.8% | $2,756 |
| 2019 | +49.2% | $4,112 |
| 2020 | +45.8% | $5,995 |
| 2021 | +41.2% | $8,465 |
| 2022 | -1.2% | $8,364 |
| 2023 | +31.1% | $10,965 |
| 2024 | +7.8% | $11,820 |
| 2025 | +76.1% | $20,815 |
| 2026 (to Dec 4) | +29.9% | $27,023 |

## 4. Monte Carlo

**A) 10,000 reshuffled histories.** Orbit's real months were drawn in random order to build 15-year paths. Each month keeps its real crash days and rallies.

| | 5% (bad luck) | 25% | Median | 75% | 95% (good luck) |
|---|---|---|---|---|---|
| Return per year | 13.8% | 20.1% | 24.7% | 29.6% | 36.7% |
| Worst drop | -47.6% | -37.7% | -32.7% | -28.6% | -24.0% |
| Losing years (of 15) | 0 | 1 | 2 | 3 | 5 |

Chances across those histories:

| Outcome | Chance |
|---|---|
| 15-year return below 0% | 0% |
| 15-year return below 10% a year | 1% |
| 20%+ a year | 76% |
| 25%+ a year | 48% |
| A fall worse than -40% at some point | 17% |
| A fall worse than -50% at some point | 3% |

What $1,000 becomes:

| | 5% | Median | 95% | Chance of being below $1,000 |
|---|---|---|---|---|
| After 1 year | $884 | $1,248 | $1,799 | 15% |
| After 3 years | $1,062 | $1,948 | $3,608 | 3.5% |
| After 5 years | $1,373 | $3,034 | $6,693 | 1% |

**B) Sloppy execution (500 runs).** Each run used a random gear delay of 1 to 5 days and costs of 1× to 5×, and skipped each chosen stock with a 20% chance.

| | Worst | 5% | Median | 95% | Best |
|---|---|---|---|---|---|
| Return per year | 12.6% | 15.0% | 19.5% | 23.6% | 26.4% |
| Worst drop | -43% | -40% | -36% | -32% | -30% |

- Delays barely matter (about 1 to 2 points).
- High costs matter more: 5× costs takes about 4 points off.
- Missing stocks matters most. Orbit's return leans on holding the few huge winners (NVDA, MU, AMD in their big years).

**C) Luck test (500 runs).** Each month, hold a random half of the same candidates, with the same gear.

| | Worst | 5% | Median | 95% | Best |
|---|---|---|---|---|---|
| Return per year | 12.0% | 15.0% | 18.3% | 21.3% | 23.6% |
| Worst drop | -44% | -38% | -33% | -28% | -26% |

Orbit's 24.7% beat all 500 random runs. But the quarterly-revenue version (18.1%) is no better than random. The two rankings disagree on about 1 in 4 stocks each month, and that difference is worth about 6 points a year.

## 5. What this means

- **Plan on 18 to 21% a year, with a -35% to -40% worst drop.** Treat 24.7% as the good case. That is still better than SPY or QQQ, with a smaller worst drop than holding chips (SOXX -46%).
- **The gear is what makes it safe.** Without it, the same stocks fell 45% at worst. With it, the worst drop was 34%, and 2022 was -1%.
- **The revenue-growth ranking needs proving in the forward test.** It is the part that is not yet trustworthy.
- **Expect years like 2018 (-17%) and 2015 (-8.5%).** Expect a 15% chance of being down after any 12 months.

## Files

- `refresh.py`: SEC filings, prices and macro refresh.
- `revenue.py`: point-in-time annual and quarterly revenue growth.
- `orbit.py`: the rules and backtest engine.
- `finalize.py`: final run, today's list, summary.
- `montecarlo.py`: tests A, B and C.
- Output data:
  - `orbit_list_today.csv`
  - `monthly_rankings.csv` (every month's candidates and picks since 2011)
  - `orbit_equity.csv`
  - `orbit_summary.csv`
  - `mc_bootstrap.csv`
  - `mc_sloppy.csv`
  - `mc_random_half.csv`
- Price and filing data sit in `/tmp/claude-0` (temporary). Re-run `refresh.py`, then `orbit.py` and `finalize.py`.
