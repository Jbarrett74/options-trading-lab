# Single calls and puts under $30, 2026-12-22

The user turned down the spreads in alt1222.md and asked for single calls and puts for now. This compares the call and the put closest to the $30 cap (fees included) on SPY, QQQ and IWM at three expirations. It is a screen, not a PREREG test. Nothing here has a proven edge.

The $30 cap was dropped at 12:43pm ET the same day. The last section redoes this with up to $60 a trade and changes the pick to the IWM 1/15 278 call.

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

## Up to $60 a trade (added 12:52pm ET)

At 12:43pm ET the user dropped the $30 cap ("when did i say it had to be 30 it can be whatever you think"). It had been Claude's number. Same test and same quotes, now for every saved call and put with an ask of 0.20 to 0.59 (wide.py). This is the priciest call that fits at each expiration.

| Contract | Bid / ask | Distance | Average $ | Wins % | Same date, wins of 26 |
|---|---|---|---|---|---|
| IWM 1/15 278 call | 0.56 / 0.58 | +4.9% | +5.6 / +1.6 / -1.4 | 69 / 65 / 62 | 17 / 15 / 14 |
| IWM 1/8 275 call | 0.51 / 0.55 | +3.7% | +5.3 / +2.1 / -0.1 | 68 / 65 / 62 | 16 / 16 / 13 |
| IWM 12/31 271 call | 0.52 / 0.55 | +2.2% | +6.6 / +4.8 / +3.5 | 67 / 66 / 64 | 15 / 14 / 14 |
| SPY 1/15 765 call | 0.33 / 0.35 | +5.5% | -0.6 / -5.2 / -8.9 | 62 / 54 / 48 | 14 / 13 / 11 |
| SPY 1/8 753 call | 0.54 / 0.57 | +3.8% | +0.2 / -4.6 / -8.1 | 62 / 58 / 54 | 15 / 13 / 13 |
| SPY 12/31 744 call | 0.53 / 0.56 | +2.6% | -0.7 / -3.7 / -6.0 | 59 / 57 / 55 | 13 / 13 / 13 |
| QQQ 1/15 725 call | 0.30 / 0.31 | +9.2% | -1.5 / -6.5 / -10.1 | 59 / 50 / 43 | 14 / 13 / 9 |
| QQQ 1/8 705 call | 0.55 / 0.57 | +6.1% | -0.8 / -6.3 / -10.8 | 61 / 55 / 51 | 14 / 13 / 13 |
| QQQ 12/31 692 call | 0.57 / 0.59 | +4.2% | -1.8 / -5.7 / -8.4 | 58 / 54 / 52 | 15 / 12 / 12 |

Every put lost on average again.

What this shows
- On modeled prices the 278 call does a little better per dollar than the 282 call (+10 / +3 / -2% of the price against +9 / -2 / -10%), because it sits closer to today's price.
- At real prices there is no difference (real8.py). Calls like the 278 hit +50% in the same 5 of the last 8 Decembers as the 282 type, and both averaged -4% of the price paid. The 2020 win is counted at the target only, because that day's opening price looks like a stray quote.
- So going from $30 to $60 doubles the swing and adds little to the odds. [Likely]
- The 12/31 call scored best on modeled prices, but its type hit in only 1 of 8 real Decembers (above), so it stays out. The 1/8 type was not checked at real prices.
- Sell target (targets278.py, 12:50pm quotes, vol shift 0.3 / 0.5). Selling at +50% averaged +$0.7 / -$2.5 a trade with 64% / 60% wins. Selling at triple averaged +$6.5 / +$2.1 with 35% / 33% wins, ahead in all three periods (2000-2008, 2009-2017, 2018-2026) and in 19 / 18 of 27 years. The +50% target stays. Winning 1 time in 3 would likely trip the 3-loss stop, and the gain is modeled, not proven.

Pick if a trade is wanted: IWM 1/15 278 call at 0.59 or less, sell order at 0.89, out by 3pm ET Tue 1/12.
- Risk gate PASS at 12:49pm ET. Max loss $59.04, open risk $55.08 to $114.12 of $200.
- A win makes $29.92, so break-even needs about 66% wins. Tests give 60 to 69%. No proven edge.
- It needs IWM near 268.1 on 12/23, 270.0 by 12/28, 271.2 by 12/31, 273.4 by 1/5 and 274.8 by 1/8 (265.19 at 12:50pm ET).
- It points against the open IWM 253/251 put spread. If IWM sits near today's price into mid January both lose, up to $114.12 in total.

Scripts added: wide.py, targets278.py. real8.py and real8_bars.csv now include the eight contracts like the 278 call.

## The call and the put spread together (added 1:05pm ET)

The 278 call filled at 0.59 at 12:55pm ET. The user then asked why the put spread is still open against the same trade. Each proposal said the two point opposite ways, but the pair had not been tested. both.py runs both through the same past IWM moves with their own exits. The call sells at 0.89 or on 1/12. The spread sells at 1.10 or is held to 1/15. Quotes 12:57pm ET, IWM 265.13, VIX 17.65, spread 0.205 mid and 0.18 to sell now. Ranges cover moves scaled to today's VIX or left raw, and an implied vol shift of 0.3 or 0.5.

| Past windows | Call hits 0.89 | Spread hits 1.10 | Both hit | Neither hits | Pair ends ahead | Holding the spread is worth |
|---|---|---|---|---|---|---|
| All since 2000 (6,659, overlapping) | 60 to 64% | 22 to 24% | 7 to 10% | 22 to 25% | 11 to 15% | $25 to $28 |
| 2018 on (2,233, overlapping) | 61 to 65% | 23 to 26% | 7 to 10% | 20 to 23% | 13 to 17% | $26 to $30 |
| Same date, 26 years | 54 to 65% | 15% | 8 to 12% | 31 to 38% | 8 to 12% | $17 |

"Pair ends ahead" counts the full price of both, $114.

What this shows
- They were never a planned pair. The spread was a bearish call on small caps on 12/15 at IWM 258.72. The 278 call came out of today's screen as the least bad price among single calls and puts, not from a view that IWM must rise.
- The usual result is about -$25: the call makes $30 and the spread expires worthless for -$55. One win does not cover the other trade.
- About $35 to $37 of that is already lost on the spread and does not come back by selling it. Selling now gets about $18. Holding was worth $17 to $30 on average, so there is no money reason to sell. [Likely]
- The spread pays when IWM drops, which is when the call loses. In those windows it was worth $42 to $50 on average over the full history, but only $10 to $20 in the same-date years. [Uncertain, 26 windows]
- Selling the spread at a loss would be the third loss in a row and would stop new proposals for the rest of this week.

- From here, leaving out what the spread had already lost (mids 0.59 and 0.21), the pair ended higher in 62 to 80% of windows and averaged -$12 to +$16, so close to even. A call win with the spread at zero is about +$9, the worst case is -$80.
- On 12/15 Claude had told the user not to hold a bullish IWM bet next to this spread because the two cancel out. The 278 pitch did not repeat that.

View: leave the spread. At 1:10pm ET Claude also suggested undoing the call at about cost, since it has no proven edge and should not have been pitched next to the spread. Script added: both.py.
