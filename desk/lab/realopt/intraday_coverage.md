Intraday coverage of Robinhood option bars (probe run 2026-12-14)

Data: desk/lab/realopt/intraday_coverage.csv (19 rows). Read-only probes; no orders touched.
Contracts: near-the-money SPY calls, 0DTE (expiry = probe date), strike = round(prior-day SPY close
from desk/lab/data/spy_daily.csv). Per the coordinator's budget change, Jan of each year 2019-2026 plus
2026-11-18 were probed for full sessions; Jul was probed only for 2019. Extra checks used a
one-hour window (20:00-21:00Z) to save budget; the csv note says so on each such row.

Answer
- [Certain] There is no start date after which expired-option intraday bars are real. Every
  full-session 5-minute probe from Jan 2019 to 2026-11-18 is gap fill: 77 or 78 of 78 bars carry
  "interpolated": true, flat at one price (the prior close).
- [Certain] Real 5-minute bars exist only for recent sessions. Sessions 2026-12-11 (78 of 78 real
  for SPY; 12 of 12 for QQQ and IWM in the last hour) and 2026-12-04 (12 of 12) are real.
  Sessions 2026-12-01, 2026-11-25 and 2026-11-18 are fully interpolated.
- [Certain] An ACTIVE contract (SPY 2027-01-15 730C) is also fully interpolated on the 2026-11-18
  session. So this is not an expired-contract purge.
- [Likely] Robinhood keeps option 5-minute bars on a rolling window of roughly 7 to 9 trading
  sessions. The cutoff on 2026-12-14 fell between the 12/01 and 12/04 sessions. Sessions 12/02 and
  12/03 were not tested.
- [Certain] "minute" bars were not real even for the latest session (2026-12-11, 1 trading day
  old): two windows (15:00-15:10Z, 20:30-21:00Z) were all interpolated. Their flat values equal
  the 5-minute close just before each window.
- [Uncertain] Minute bars may be real only for the current session or the past day or two. Not
  tested on a live session.

Older sessions: a single real bar
- [Certain] In 2019-2022 (5 of 6 probes) exactly one bar is not flagged as interpolated, usually
  the 20:55Z bar. 2023-2026 show none.
- [Likely] That bar is an end-of-day leftover, not intraday data. Its close matches intrinsic value
  at the close: 2021-01-13 379C 0.78 vs SPY 379.79; 2020-01-15 327C 1.17 vs 328.19; 2019-01-16
  260C 0.93 vs 260.98.
- [Uncertain] Its high and low may cover more than the last 5 minutes. On 2019-01-16 that bar
  (O1.22 H1.36 L0.87 C0.93) does not match the daily bar for the same contract (O0.68 H1.99 L0.68
  C0.68).
- Treat it as unusable for intraday entries.

Sanity of the real recent bars
- [Certain] 2026-12-11 closes are close to intrinsic at the close:
  - SPY 704C: 1.41 vs SPY 705.29.
  - QQQ 633C: 7.51 vs QQQ 640.57.
  - IWM 264C: 0.03 vs IWM 263.25, so it expired out of the money.
- [Certain] The 20:55Z bars sometimes open well away from the prior bar's close (SPY 2.62 vs 1.87;
  QQQ 8.18 vs 6.68). Closing prints are noisy, so do not use the last bar's open as a fill price.

What this means for pricing 0DTE/1DTE trades on real data
- [Certain] Historical 0DTE/1DTE backtests cannot use Robinhood intraday option prices for
  anything older than about two weeks. That includes entries at the open, mid-session exits and
  intraday stops. They still have to use the engine (Black-Scholes on realized vol x IV factor)
  for intraday marks.
- [Likely] Real Robinhood data can still check daily closes (daily bars go back to late 2017) and
  settlement against intrinsic value. Those checks are fine for exit-at-close or hold-to-expiry
  rules. They are not fine for intraday entry and exit rules.
- [Likely] The only way to build a real intraday option history from this source is to save
  forward. A scheduled read-only job would pull 5-minute bars for the relevant SPY/QQQ/IWM
  0DTE/1DTE strikes at least weekly, well inside the retention window. Daily is safer. The 5-minute
  data would build up from now on, so after 100 sessions there would be about 100 sessions of real
  marks. That is enough for a coarse check only.
- [Uncertain] Retention may differ for other tickers, intervals (10minute, 30minute, hour) or
  bounds ("24_5"). None were tested.

Caveats
- One contract per session. Liquidity differences cannot explain the result: deep ITM and ATM
  0DTE SPY contracts, which trade heavily, were also fully interpolated.
- The retention-window estimate rests on 4 sessions near the cutoff.
- The 2026-12-01 strike came from the 11/27 close, because 11/30 is missing in spy_daily.csv.
