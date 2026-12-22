# Idea backlog for the daily research run (started 2026-12-15)

Rules: one line per idea. Mark each one tested with its registry family and verdict. Each new idea must be a different mechanism from everything in desk/registry.csv, not a parameter tweak of a failed one. Pre-register in desk/specs/ before running. Design period first, stop at the first failed stage.

Untested ideas (seed list, add more as they come up)
- VIX term structure: VIX above its 20-day mean by X points -> SPY bull put spread 7-14 days out.
- Post-gap fade: SPY gaps down over 1% and closes green -> 1-wide call spread to the next Friday.
- Month-end flows: last 3 sessions of the quarter, SPY put spread sold vs random 3-session windows.
- Opex week vs non-opex week drift for SPY, sold as credit spreads.
- Long calendar spread on SPY when 1-week IV exceeds 1-month IV (inversion).
- Low realized vol (rv20 under 10%) -> SPY iron condor 14 days out.
- High VIX (over 30) -> SPY bull call spread 30 days out.
- Overnight vs intraday: buy SPY call spread at close only after down days with VIX rising.
- Holiday effect: session before US market holidays, SPY 1-wide bull put to next expiry.
- QQQ/SPY relative strength: QQQ 5-day return minus SPY over 2% -> SPY call spread.
- IWM vs SPY mean reversion: spread of 20-day returns over 2 standard deviations.

Tested
- H3 one-night bull put (2026-12-15): fail on design, all 3 variants negative.
- batch1216 (2026-12-16), all fail on design: VIX spike, gap-down reversal, quarter end, quiet-market condor (infeasible), VIX over 30 (no fit), pre-holiday, QQQ leads SPY, IWM-SPY stretch both ways, three down days with VIX up, opex week. See desk/results/batch1216.md.
- batch1217 (2026-12-17), all fail on design: weekly put-write, earnings season, 52-week high, overextended above SMA20, golden cross, NR7 in uptrend, QQQ gap-up continuation. See desk/results/batch1217.md.
- Skipped 12/17: IV-inversion calendar (no historical IV term structure), turn of month (same flow mechanism as I3).
- fomc (2026-12-18), all fail on design: pre-FOMC drift, momentum into FOMC, decision-day follow-through. FOMC dates 2005-2021 now in data/reference/fomc_2005_2021.json. See desk/results/fomc.md.
- cpi (2026-12-18), all fail on design: pre-CPI long, pre-CPI premium sale, CPI-day follow-through. CPI dates 2008-2021 in data/reference/cpi_2005_2021.json. See desk/results/cpi.md.
- event_fade (2026-12-18): CPI fade -15.03 (n 58) and FOMC fade -14.79 (n 38) on validation 2018-2022, both worse than following the move. The design-period hint did not hold. See desk/results/event_fade.md.
- Earlier note: fading the CPI-day move (C3 baseline) was about flat (-$0.18, n 89) and fading the FOMC-day move lost $3.87. Seen on design data, so any test of an event-day fade must be pre-registered and judged on validation 2018-2022 only, with this look flagged.
- batch1218 (2026-12-18), all fail on design: VIX one-day crush, rich premium (VIX over realized vol), low-VIX complacency, 20-day low in an uptrend, year-end last 5 sessions. See desk/results/batch1218.md.
- realprice_retest (2026-12-18): engine checked against 428 real SPY option closes. Not too harsh overall; call spreads about $4 too pessimistic, put spreads about $3.6 too optimistic. Earlier conclusions stand. See desk/results/realprice_retest.md.
- Peek, not a test (2026-12-18, in-sample, 21 years 2005-2025): SPY from the December quad-witching close rose +1.09% on average over 8 sessions and +1.24% over 13, against +0.31% and +0.50% for all windows. Up 16/21 and 15/21 years. With 21 trades it can never reach gate 2 (100 trades), and L5 (similar window, priced as call spreads) failed. Do not count this as evidence.
- Christmas peek (2026-12-18, SPY raw closes 2000-2025, 26 years, in-sample, not a test; desk/lab/strategies/v2designs/xmas_peek.py). December expiration close to the last close before Christmas: up 17/26, mean +0.56%, against 56% and +0.10% for random windows of the same length (p 0.24). Santa window (last 5 December sessions and first 2 of January): up 19/26, mean +0.92%, against 58% and +0.21% (p 0.09), but 2013-2025 averaged +0.03% and 2023, 2024 and 2025 were all down. Expiration close to Dec 31: up 16/26, mean +0.66%, against 60% and +0.24%. A rise above +1.64% by Dec 31 happened in 7/26 years, against 29% of all 8-session windows, so the season does not help far out-of-the-money call spreads.
- January window peek (2026-12-19, in-sample, not a test; desk/lab/strategies/v2designs/jan_window_pick.py). December expiration close to the 4th January session: up 18/26, mean +1.18%. Priced on the 12/18 closing 1/8 calls, only the near-the-money 734/735 stayed positive in both halves and after scaling past moves to today's implied vol (+5.8 per trade scaled, +13.8 raw). Farther out-of-the-money spreads look good only because past years were more volatile than today.
- batch1221 (2026-12-21), all fail on design, entry at the next open: M1 close at the day's low (IBS) -2.77 (n 171), M2 VIX up on an SPY up day -13.34 (n 82), M3 Halloween half-year -7.21 (n 189), M4 intraday selling under overnight buying -9.99 (n 128), M5 narrow leadership -18.05 (n 56), M6 high-volume up day -15.81 (n 39), M7 failed breakout -13.43 (n 93), M8 calm streak long volatility -1.30 (n 138; beat buying volatility every day by +13.33, t 3.14), M9 month-end rebalancing -9.20 (n 58). See desk/results/batch1221.md. Ideas judged too close to tested mechanisms are listed at the end of desk/specs/batch_2026-12-21.md.
- batch1222 (2026-12-22), cross-asset signals, all fail on design: P1 the desk's own daily filter without gamma (trend plus 4 of 6 overseas funds) -9.82 (n 604), P2 credit warning -12.19 (n 112), P3 rate shock -16.76 (n 178), P4 utilities leading -26.68 (n 238), P5 dollar surge -14.57 (n 176), P6 oil spike -14.09 (n 139), P7 emerging markets leading +1.93 (n 321, t 0.71, -2.66 at x1.5 costs), P8 stocks and bonds down together -4.33 (n 70), P9 Friday half-hour momentum +1.80 (n 209, t 0.62), P10 Friday late buying +5.57 (n 384, t 2.58, seen on design data first). See desk/results/batch1222.md. Skipped as too close: gold and copper, semiconductor leadership, bonds up on a down day.
- Small-spread screen (2026-12-22, in-sample, not a test; desk/lab/strategies/alt1222/). 227 SPY, QQQ and IWM debit spreads compared with past moves at the user's request. IWM 276/278 calls exp 1/15 looked cheapest. The +50% take-profit turned its average from about +$6 to +$9 (far target of 1.45) into about -$1. Idea for a real test: fixed far target against the +50% target on low-cost spreads, on real option prices. See desk/results/alt1222.md.
- Single-option screen (2026-12-22, in-sample, not a test; desk/results/singles1222.md). 18 calls and puts under $30 on SPY, QQQ and IWM. Every put lost on average. IWM calls came closest to break-even, and the 12/31 IWM call that looked best on modeled prices hit its target only 1 time in 8 at real prices.
