# Findings digest

Each line was checked against the committed files named. Model results are simulations, not real fills.

## 1. Long calls and puts (2026-11-11) - `backtests/single_options/`
- No entry rule beat a random-direction baseline out of sample at realistic option prices (IV 1.2-1.4x realized).
- Median trade -50% to -100%. 87-100% of simulated $273 accounts went broke at $80 per trade.
- At $0.80 or less, contracts sit far out of the money (7-day: SPY ~3%, AAPL ~5%, NVDA ~7.5%, TSLA ~14%).

## 2. Debit spreads costing $50 or less (2026-11-11) - `backtests/debit_spreads/`
- 0% of configurations positive out of sample. Worse than single options, because the short leg caps the right tail and four bid/ask crossings add cost.

## 3. Credit spreads on SPY and QQQ (Fable, 2026-11-12) - `backtests/credit_spreads/`
Data: daily bars 2017-06 to 2026-11, last 30% (entries from 2024-01-25) held out. Costs calibrated to live SPY quotes: max($0.01, 1% of leg) per side plus $0.04 per contract. Skew added (puts dearer).
- No setup passed the pre-written out-of-sample rule (`best_IS_config_OOS_check.csv`, all 48 rows "fail").
- Selling every day and holding (`always_baseline.csv`), out-of-sample mean return on risk:
  - IV factor 1.0: -3% to -12% (negative everywhere).
  - IV factor 1.2: about -3% to +1%.
  - IV factor 1.4: 0% to +8%.
  - VIX-based IV: SPY slightly positive, QQQ slightly negative.
  - So the answer depends on the IV assumption. The test cannot show an edge of its own.
- Win rates 69% to 94% across all IV modes (77% to 94% at IV 1.2 and VIX); worst losses near full width (about -$265 to -$290 on 3-wide).
- Exits made things worse. Stops at 2x credit and closing a day early lowered returns.
- Event filter (skip if CPI, FOMC, or NVDA earnings for QQQ falls before expiry) raised averages but left too few trades to pass.
- Closest miss, SPY put spread 0.15 delta, $1 wide, 21 days, hold, event filter, IV 1.2 (`grid_IS_vs_OOS.csv`): 63 out-of-sample trades, 96.8% wins, mean +$1.95, median +$5.14, worst -$94.90. Two losses wiped out most of 61 wins.

## 4. 20-ETF credit spread scan (Fable, 2026-11-12) - `multi_etf_*.csv`
- 60 picks (best in-sample per ticker and structure), each checked under IV 1.0, 1.2 and 1.4.
- 3 picks passed under all three: EEM put 0.20 delta, XLU put 0.20 delta (both: $1 wide, 21 days, hold, high-vol rule, event filter), XLE call 0.10 delta ($1 wide, 21 days, take profit at 50%, event filter).
- EEM and XLU had zero out-of-sample losses on 10-12 non-overlapping trades, so the loss tail was never tested. About 0.6 false passes were expected by chance across 60 picks.
- Live check on 2026-11-12: all three fail at real bid/ask (see section 5).

## 5. Live reality check (2026-11-12, about 11:23am ET) - `paper_trading/credit_arm/`
| Setup | Conservative credit | Max loss | Result |
|---|---|---|---|
| SPY 732/731 put, Dec 4 | $0.049 | $95.08 | Paper entry |
| XLU 42.5/41.5 put, Dec 4 | -$0.031 | - | Skip: quotes too wide |
| EEM 58/57 put, Dec 4 | -$0.001 | - | Skip: quotes too wide |
| XLE 70/71 call, Dec 4 | $0.029 | - | Skip: below $0.03 floor |

The one entry risks $95 to make $4.92 with a risk-neutral 83% chance of full profit. Using those odds the expected value is negative. A positive result needs implied volatility to overstate the real move, which is the premium the backtest could not confirm.

## What this means
- Three strategy families tested; none has shown an edge that survives real costs.
- The $50-$100 risk cap is the binding problem. It forces $1-wide spreads, where the bid/ask eats most of the credit (credit spreads) or forces far out-of-the-money bets (debit spreads, long options).
- The paper test is the only remaining evidence source. It must not be over-read: 2 weeks is a tiny sample.

## Unverified inputs (from Fable's notes)
- Aug, Sep and Oct 2026 CPI dates in `events.csv` were typed from memory and are marked unverified.
- Option prices are modelled, not historical.
- Costs come from one calm-morning snapshot.

## 6. VRP study "Strategy B" put spread (2026-11-23) - `backtests/vrp_study/`
Source: sam-bateman/vrp-harvesting-study (no license; rules re-implemented from the README, code not read). SPY + VIX daily from FMP 1993-2026, 403 monthly trades, OOS = last 120 (2016-11 to 2026-10). Modeled prices.
- (A) study structure (-0.30 / -0.10 delta): OOS mean positive at all 4 IV settings (+$16.70 to +$157.53 per spread), but t-stats 0.3-2.9, return on risk negative at IV x1.0, and a random-direction spread made about the same. Worst trade about -$2,500; average max loss $1,715-2,308 per spread. Not tradable at this account's size.
- (A36) reported 3.6% strike gap: fails (negative at x1.0).
- (B) sized to $45 max loss: fails (1 of 4 settings positive); only 32-47 of 120 months tradable after costs.
- One-month calibration (2026-10) vs real prints: the study's VIX pricing overstated the credit by 27-38%.
- Conclusion: no edge at a $45 risk cap. The positive result at full size depends on the IV-over-realized assumption.

## 7. Trend-filtered 1-wide debit spreads, the user's real-money rule shape (2026-12-07) - `backtests/spy_1min/results_trend_spread.md`
SPY 2000-2026, one entry per week: 1-wide debit spread, short strike about 2% out of the money, about 11 days to expiry, held to the day before expiry. Bear version only when SPY is below both its 20- and 50-day averages, bull version only above both. Black-Scholes pricing at IV = 0.9 / 1.1 / 1.3 x 20-day realized vol, $0.02 half-spread per leg each way, plus fees.
- Every version lost money on average under every IV setting.
- The trend filter helped the bear side a lot (avg return on risk -8% vs -32% unfiltered at IV 0.9), but did not make it positive.
- Win rates 17-26%: a 2% out-of-the-money spread needs a real move, and the bid/ask (about $0.08 round trip on a $0.30-0.40 debit) eats much of the edge.
- Limits: modeled prices, not real fills; overlapping signals; no gamma or overseas check in the test.

## 8. Today's real-priced SPY 712/711 put spread, replayed on every Monday since 2000 (2026-12-07) - `backtests/spy_1min/results_fixed_cost_put_spread.md`
- Question: at today's real conservative price (0.36 debit + $0.08 fees, short strike 1.66% below spot, 9 sessions to expiry), has this spread paid on average? No option model is used. Strikes are scaled to each Monday's 10:07am price and held to expiry.
- No filter: 1,168 Mondays, 20% win, -$16.27 average per spread. Break-even needs about 36% wins.
- Trend down (below SMA20 and SMA50): 340 trades, 27% win, -$9.19. The filter helps but stays negative in both 2000-2017 and 2018+.
- Trend down plus realized vol like today (RV20 20-34%): 92 trades, 33% win, -$3.39, t -0.49. Closest to break-even, still negative.
- Post-CPI weeks with trend down (2022+): 15 trades, +$3.92, t +0.21. Too few to mean anything.
- Verdict: no edge. The trend check moves this trade from a clear loser to about break-even at best. Overseas and gamma checks could not be tested (no history in this data). The study holds to expiry, which differs from the real exit rule.

## 9. FOMC or CPI inside the holding window, same put spread shape (2026-12-08) - `backtests/spy_1min/results_event_window_put_spread.md`
- Question: the real rule blocks trades with an event before expiry, and every 7+ day expiry this week holds FOMC (12/9) and CPI (12/10). Do event windows pay the 1-wide put spread 1.5% out of the money differently from quiet windows?
- Daily 10:07am entries, 8-session hold, debit fixed at today's 0.37 + $0.08 fees, strikes scaled to spot. Data 2022-01-12 to 2026-03-27 (event calendar starts 2022; the 1-minute file ends March 2026).
- No event in window: 480 entries, 21% win, -$15.96. FOMC in window: 272, 23%, -$14.27. Both FOMC and CPI: 89, 26%, -$11.40.
- Trend down and no event: 124, 17%, -$20.14. Trend down with both events: 19 entries, 37%, -$0.24, t -0.01.
- Event windows move SPY more (average absolute 8-session move 2.96% with both events vs 1.94% with none), so a cheap out-of-the-money spread finishes in the money more often. But the debit is fixed at today's price, and real puts cost more before events, so the event rows are an upper bound.
- Verdict: no edge. Events raise the hit rate but no cell is positive, and the best one has 19 overlapping entries. This does not argue for dropping the event rule.

## 10. Bullish mirror: SPY 1-wide call spread 1.55% out of the money at a fixed 0.40 (2026-12-09) - `backtests/spy_1min/results_call_spread_mirror.md`
- Question: the user now wants bullish candidates too. Has today's paper call spread (738/739 exp 12/18, 0.40 + $0.08 fees, 7 sessions) paid on average? Daily 10:07am entries 2000 to March 2026, strikes scaled to spot, held to expiry.
- No filter: 6,510 entries, 26% win, -$14.13. Break-even needs about 40% wins.
- Trend up (above SMA20 and SMA50), the filter the rule would use for a bullish trade: 3,626 entries, 19% win, -$21.10. The worst row.
- Trend down: 1,774 entries, 37% win, -$3.36. 2018+ only: +$2.71, t +0.46. Not significant.
- Like today (below both averages, within 1% of SMA20): 341 entries, 31% win, -$9.76.
- Why the trend-up row is worst: calm uptrends have low volatility, so a 1.55% rise in 7 sessions is rare. The fixed 0.40 debit also overstates the real cost in calm markets, so that row is too harsh by an unknown amount.
- Verdict: no edge. The trend-up check does not help the bullish side at this price and may hurt it.

## 11. Down open with trend down, today's exact setup (2026-12-10) - `backtests/spy_1min/results_down_open_put_spread.md`
- Question: SPY opened about 1% lower after CPI with the trend down and overseas down. Does a 1-wide put spread about 1.5% out of the money (today's 707/706 at 0.42 + $0.08 fees, 6 sessions to 12/18) pay after a down open? Daily 10:07am entries 2000 to March 2026, strikes scaled to spot, held to expiry.
- No filter: 6,511 entries, 19% win, -$22.76. Break-even needs about 42% wins.
- Gap of -0.75% or worse at 10:07am plus trend down (today): 512 entries, 27% win, -$15.36, t -3.21. Negative in both 2000-2017 and 2018+.
- CPI days with a gap of -0.5% or worse: 13 entries, -$3.62. Too few to mean anything.
- Verdict: no edge. A down open with the trend down does not make this spread pay at today's price. The down open does not keep going often enough to beat the cost of a 1.5% out-of-the-money spread.

## 12. Distance from spot: 1-wide SPY put spreads from at the money to 1.4% out of the money (2026-12-11) - `backtests/spy_1min/results_put_spread_distance.md`
- Question: would the rule do better with spreads closer to spot? Six 1-wide put spreads on the 12/18 expiry, priced from live 12/11 quotes (SPY 703.92): 704/703 at 0.51 conservative (0.42 mid), 702/701 at 0.54 (0.40), 700/699 at 0.49 (0.37), 698/697 at 0.48 (0.355), 696/695 at 0.46 (0.29), 694/693 at 0.43 (0.295). Daily 10:07am entries 2000 to March 2026, strikes scaled to spot, 5-session hold.
- Trend down, conservative fills: at the money -$7.79 (1,776 entries, 43% win, t -2.98), 0.6% out -$12.77, 1.4% out -$16.28. Closer to spot loses less, but every row loses in both 2000-2017 and 2018+.
- Same rows at mid prices: all within about $3 of zero (at the money +$1.21, t +0.46). The loss at conservative fills is mostly the bid/ask. On a 1-wide spread it is 0.09 to 0.17, which is $9 to $17 per trade.
- Like today (trend down and the prior day down 1% or more): at the money -$8.52 (513), 1.4% out -$14.55. No better than trend down alone.
- The at-the-money 704/703 at 0.51 also fails the reward/risk rule (0.49 / 0.51 = 0.96).
- Verdict: no edge. Moving closer to spot cuts the loss but does not remove it. The friction of a 1-wide spread is the main cost. A wider spread would cut that friction per dollar risked but breaks the $45 max loss, so the rule as written has no tested way to win. Caveat: one day of quotes at elevated IV (27-29%) used as a fixed debit, no option model.

## Data warning (2026-12-13, corrected 2026-12-22): sections 7 to 12 read the wrong price bars
The SPY 1-minute file holds US/Eastern times and is stored newest bar first until October 2025. The scripts behind sections 7 to 12 read the times as UTC, took the first row they met as the "10:07am" entry and the last row as the "close". So through October 2025 the entry was really the last evening bar (about 8pm ET) and the "close" was about 1:30pm or 2:30pm ET. The 12/13 version of this note had it the other way round.

The six studies were rerun on 2026-12-22 with the bars sorted and the right clock. Every "no edge" verdict holds. The quoted dollar averages change:

| Section | Quoted | Corrected |
|---|---|---|
| 7, bear spread with trend filter, lowest volatility setting | -$2.77 | -$3.30 |
| 8, every Monday | -$16.27 | -$15.55 |
| 8, trend down and similar volatility | -$3.39 | -$10.12 |
| 8, after CPI with trend down | +$3.92 (15 trades) | -$5.31 (13 trades) |
| 9, no event / both events in the window | -$15.96 / -$11.40 | -$15.77 / -$10.11 |
| 10, call spread with trend up | -$21.10 | -$18.51 |
| 10, call spread with trend down, 2018 on | +$2.71 (t 0.46) | +$3.29 (t 0.56) |
| 11, down open with trend down | -$15.36 (512 entries) | -$12.89 (312 entries) |
| 12, trend down, at the money / 1.4% out | -$7.79 / -$16.28 | -$7.03 / -$15.19 |

desk/lab/engine.py and the 0DTE and Saty loaders sort the file, so they are not affected by the order. Do not quote study_long_otm.py or spy_baserate.py until they are rerun. They read the file the same faulty way.
