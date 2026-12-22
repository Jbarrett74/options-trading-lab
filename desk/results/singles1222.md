# Single calls and puts under $30, 2026-12-22

The user turned down the spreads in alt1222.md and asked for single calls and puts for now. This compares the call and the put closest to the $30 cap (fees included) on SPY, QQQ and IWM at three expirations. It is a screen, not a PREREG test. Nothing here has a proven edge.

Setup
- Quotes from 12:08 to 12:36pm ET (singles_quotes.csv). SPY 724.85, QQQ 663.91, IWM 264.85, VIX 18.05.
- Buy at the ask, sell at +50% with a resting order, or at the mid minus half the quote width on the time stop. Fee $0.04 each way. Time stops 3pm ET on 12/30, 1/7 and 1/12.
- Past moves are every start since 2000 (about 6,700, overlapping), scaled to a VIX of 18.05.
- Three numbers per cell. Implied vol held fixed, then falling 0.3 and 0.5 points for each 1% the ETF rises (and rising when it falls). Saved quotes show 0.5 to 0.8 on SPY and IWM, so the first number flatters calls and is harsh on puts.
- Break-even needs about 66% wins, because a win makes $14.92 and a full loss costs $29.04.

| Contract | Bid / ask | Distance | Average $ | Wins % |
|---|---|---|---|---|
| SPY 12/31 748 call | 0.25 / 0.27 | +3.1% | -0.4 / -2.4 / -3.8 | 58 / 54 / 52 |
| SPY 12/31 670 put | 0.27 / 0.29 | -7.6% | -18.9 / -17.3 / -16.2 | 22 / 26 / 28 |
| SPY 1/8 758 call | 0.26 / 0.28 | +4.5% | +0.0 / -3.0 / -5.2 | 62 / 56 / 52 |
| SPY 1/8 615 put | 0.28 / 0.29 | -15.2% | -23.9 / -21.8 / -20.4 | 11 / 16 / 19 |
| SPY 1/15 768 call | 0.24 / 0.26 | +6.0% | -1.1 / -4.7 / -7.8 | 61 / 53 / 45 |
| SPY 1/15 560 put | 0.27 / 0.28 | -22.7% | -25.5 / -23.9 / -22.7 | 6 / 10 / 12 |
| QQQ 12/31 698 call | 0.26 / 0.28 | +5.1% | -1.6 / -3.9 / -5.7 | 55 / 51 / 48 |
| QQQ 12/31 580 put | 0.27 / 0.28 | -12.6% | -20.1 / -18.7 / -17.7 | 18 / 22 / 24 |
| QQQ 1/8 712 call | 0.28 / 0.29 | +7.2% | -0.3 / -3.8 / -6.6 | 60 / 54 / 48 |
| QQQ 1/8 525 put | 0.27 / 0.28 | -20.9% | -22.3 / -20.5 / -19.2 | 13 / 18 / 20 |
| QQQ 1/15 730 call | 0.21 / 0.23 | +10.0% | -2.6 / -6.5 / -9.6 | 55 / 45 / 37 |
| QQQ 1/15 480 put | 0.27 / 0.28 | -27.7% | -23.9 / -21.9 / -20.5 | 10 / 14 / 18 |
| IWM 12/31 273 call | 0.27 / 0.29 | +3.0% | +3.5 / +2.2 / +1.1 | 65 / 63 / 61 |
| IWM 12/31 252 put | 0.25 / 0.27 | -4.9% | -6.7 / -5.4 / -4.4 | 47 / 49 / 51 |
| IWM 1/8 278 call | 0.26 / 0.29 | +4.9% | +2.0 / -0.3 / -2.2 | 65 / 60 / 57 |
| IWM 1/8 240 put | 0.26 / 0.29 | -9.4% | -12.9 / -10.6 / -9.4 | 35 / 40 / 43 |
| IWM 1/15 282 call | 0.28 / 0.29 | +6.4% | +2.5 / -0.6 / -2.9 | 67 / 61 / 56 |
| IWM 1/15 229 put | 0.27 / 0.29 | -13.5% | -16.3 / -13.1 / -11.2 | 28 / 35 / 39 |

The two IWM finalists at real prices (real8.py). Real Robinhood daily bars for the matching expired call in the last 8 years, strike distance scaled by that year's VIX, bought at the close, sold at +50% or at the time stop. Highs that IWM's own high that day cannot explain are thrown out as junk quotes.

| Like today's | Hit +50% | Average, % of price paid | On a $29 option |
|---|---|---|---|
| 12/31 273 call | 1 of 8 | -75% | -$21.60 |
| 1/15 282 call | 5 of 8 (2018, 2020, 2022, 2023, 2025) | -4% | -$1.20 |

Same date every year (same_date.py). Today's price, starting six sessions before each year-end since 2000, implied vol shift 0.3. The 12/31 273 call won 13 of 26 (-$3.90 a trade), the 1/8 278 call 12 of 26 (-$7.20) and the 1/15 282 call 13 of 26 (-$6.40).

What this shows
- Every put lost on average. A put under $30 sits 1.6 to 3.8 times as far away as the matching call, because puts carry much higher implied vol. [Likely]
- IWM calls are the only ones near break-even. The 12/31 273 call looked best on modeled prices and failed at real ones, so it is out.
- The IWM 1/15 282 call is the pick if a trade is wanted. Expect it to win a bit more than half the time and to lose a few dollars a trade on average. [Uncertain, 8 real trades, picked from 18 finalists]
- For +50% it needs IWM near 267.50 on 12/23, 269.70 by 12/28, 271.14 by 12/31, 275.05 by 1/7 (implied vol unchanged). It closed at 0.44 on 12/21 with IWM at 267.59.
- PCE and third-quarter GDP come out 12/23 at 8:30am ET and the jobs report on 1/8 falls inside the trade. The 1/12 time stop is one day before CPI.
- The user already holds the IWM 253/251 put spread for 1/15. The two bets point opposite ways, and both lose if IWM goes nowhere ($84.12 at risk in total).

Scripts: desk/lab/strategies/alt1222/ (compare.py, real8.py, same_date.py, single.py, single2.py).
