# Orbit additions: foreign chip makers and growth software (Dec 7, 2026)

All tests use Orbit's rules unchanged:
- Rank by annual revenue growth from filings already published.
- Hold the top half, equal weight, rebalanced monthly.
- Apply the Gravity gear and 0.1% costs.
- Test period: 2012 to Dec 4, 2026.

## 1. TSM, ASML and ARM added to the chip pool

**Data:**
- Revenue in local currency comes from the SEC 20-F annual reports:
  - ASML: 2010 onward.
  - TSM: 2015 onward.
  - ARM: 2022 onward.
- Each value is used only from its filing date.
- Gaps were filled from TSM's annual reports:
  - FY2010-14, assumed known on Apr 30 of the next year.
  - FY2025: NT$3,809B, 20-F filed Apr 16, 2026, not yet in SEC data.
- ARM joins once it has a year of US prices (Sep 2024).

| Version | Per year | Worst drop | 2012-19 | 2020-26 |
|---|---|---|---|---|
| Orbit | 24.7% | -34.5% | 19.4% | 31.3% |
| Orbit + TSM | 24.3% | -34.5% | 19.3% | 30.4% |
| Orbit + TSM + ASML | 24.5% | -33.6% | | |
| Orbit + TSM + ASML + ARM | 24.3% | -33.6% | 18.9% | 31.0% |

Over the period, TSM was held in 97 months, ASML in 131 and ARM in 26.

**Result: neutral.** Adding them neither helps nor hurts. They are fine to include, and they spread the money over a few more names.

**With them added, today's list would be:**
- MU, NVDA, MRVL, ADI, AMD, MPWR, LRCX, FSLR, AVGO (unchanged from Orbit).
- **TSM** (revenue +31.6%) and **ARM** (+22.8%) come in.
- COHR drops out.
- ASML (+15.6%) misses the top half.

## 2. Growth software and AI (the "ZETA-type" rule)

**The fair test we can run without hindsight:** S&P 500 software, internet and IT-services stocks at each date, using the same ranking and gear. That is 42 names over the whole period, with about 21 in the pool and 10 held at a time.

| Version | Per year | Worst drop | 2012-19 | 2020-26 |
|---|---|---|---|---|
| Orbit (chips) | **24.7%** | -34.5% | 19.4% | 31.3% |
| Software, faster-growing half + gear | 12.1% | -27.9% | 12.7% | 11.5% |
| Software, faster-growing half, no gear | 15.4% | -47.7% | | |
| Software, all of them + gear | 11.9% | -27.4% | | |
| Chips + software in one ranking + gear | 16.7% | -23.1% | 15.1% | 18.6% |
| 50% Orbit + 50% software version | 18.8% | -24.3% | 16.3% | 21.9% |

**Result:**
- Growth software on its own makes about half of what Orbit makes.
- Ranking software by revenue growth adds nothing: about 12% with or without the ranking.
- Mixing software in lowers the worst drop (-23% to -24%), but costs 6 to 8 points a year.

**Today's software top half:** APP, RDDT, PLTR, DDOG, GEN, META, CRWD, NOW, TTD, TTWO, MSFT, ADSK, ORCL, VEEV, SNPS, GOOGL.

Two caveats:
- TTD left the index on Sep 21, 2026, but our membership file runs only to Aug 18.
- GOOG and GOOGL are both counted, so Alphabet gets double weight. Both effects are small.

## 3. ZETA itself

- **Revenue growth:** +30% in the last fiscal year (+41% on the latest four quarters). It would rank about 4th among S&P software names.
- **But it isn't in the S&P 500.** A fair test of non-index growth stocks needs prices for the companies that later failed or were bought out. Yahoo doesn't have those, so any result would look better than reality.
- **The stock since its June 2021 listing:** about +27% a year, but with a **-70% worst drop**. That is the kind of ride Orbit's safety goal is meant to avoid.

## Conclusion

- **TSM:** fine to add to Orbit (with ASML and ARM). It is neutral on returns and slightly broadens the list.
- **ZETA-type software:** not worth adding. A software sleeve built by the same rules earned about 12% a year, against Orbit's 24.7%. It lowers drawdowns only by lowering returns.
- **ZETA alone:** would need a non-index stock list we can't test fairly with our data.

## Files

- `foreign_chips.py`, `foreign_results.csv`
- `software_sp500.py`, `software_sp500_results.csv`
