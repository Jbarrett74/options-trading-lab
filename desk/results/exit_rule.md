# Sell rule test: +50% stays

2026-12-23. Rules: desk/specs/exit_rule_2026-12-22.md, locked before any result. One bug was fixed afterward and is disclosed there. Code and prices: desk/lab/strategies/exit_rule/.

## Answer
Keep the resting sell order at +50%. Selling at double or triple did not do measurably better, and both did worse from 2022 on. The rule was not proven best either. It stays because nothing beat it. [Certain about the test result, Likely about the future]

## The test
Every month from January 2018 to November 2026, buy one cheap out-of-the-money call on IWM and one on SPY, 15 sessions before the monthly expiration, at Robinhood's real closing price plus costs. Each one costs the same share of the ETF's price as a $0.55 call does today. Sell at the target, or 3 sessions before expiration. 196 trades in 106 months. 18 planned trades were left out: 13 had a real price too far from the target, 3 had no real price that day, 2 strikes were never listed.

Results in dollars on a $55 option, after the bid/ask and fees:

| Sell at | Average | Won | 2018 to 2021 | 2022 to 2026 | Average with the ETF's luck taken out |
|---|---|---|---|---|---|
| +50% (today's rule) | -$2.06 | 61% | +$1.15 | -$4.71 | -$7.75 |
| Double | -$0.77 | 46% | +$9.62 | -$9.37 | -$7.99 |
| Triple | +$0.72 | 32% | +$12.05 | -$8.66 | -$7.12 |
| No target | +$23.58 | 20% | +$25.68 | +$21.85 | -$3.28 |

No target was reported only. Without its best 5 trades it averages -$4.71, so a few giant months decide it.

## Against the locked rule
| Needed to replace +50% | Double | Triple |
|---|---|---|
| Better in both periods | No: +$8.47, then -$4.66 | No: +$10.89, then -$3.95 |
| t of 2.0 or more with luck taken out | No: -$0.23, t -0.1 | No: +$0.63, t +0.1 |
| Better at higher costs, and with fills at the target only | Yes: +$1.77 and +$1.78 | Yes: +$3.41 and +$1.06 |
| Better in the modeled 2005 to 2017 calls | Yes: +$0.81 | Yes: +$1.59 |
| Same direction when no daily highs are used | No: -$1.41 | No: -$0.52 |

## What else it showed
- Buying small calls on a schedule has no edge at any of these targets. With +50% it lost about $2 a trade, and about $8 (t -2.1) if stocks had risen a steady 7% a year.
- +50% needs to hit 63% of the time to break even here. It hit 60%, and 61% on IWM alone.
- Of the 118 trades that reached +50%, 74% went on to double and 24% would have ended as a loss while waiting for double.
- Waiting makes losing streaks longer. If trades are independent, three losses in a row show up somewhere in 20 trades about 55% of the time at +50%, 85% at double, 98% at triple.

## What it cannot say
- The margin of error on double against +50% is about $2.70 a trade, so a gap of up to about $5 either way could be hiding.
- Puts are not settled. Only 47 real put trades were on file, too few. In the modeled years waiting was clearly worse for puts (-$4.02 a trade for double), but the model misprices cheap options.
- Bid and ask history was not available. Costs are today's spread applied to every year.
- A larger free archive with real bid and ask quotes from 2008 to 2025 exists on GitHub. It was not used.

## A hint, not a result
Looking once a day at the close, and selling then if the option is at or above +50%, averaged +$4.09 against -$2.06 for the resting order (gap +$6.14, t 1.7). It was noticed after the fact, so it proves nothing. It needs new data.

## The bug
The first run said 74% of trades reached +50%. Robinhood's daily highs for cheap options are far too high on about 17% of days, and the first filter let many of them count as sales. The first run also said keep. After the fix, simulated options with the same bad highs give the right answer, and seven trades were checked by hand.

## Checked again on 2026-12-27
The code prices a sale at the opening bell too well on days when fear jumps after the open. Without any sales at the open +50% averages -$3.69 instead of -$2.06. The verdict stays: double was +$9.29 better in 2018 to 2021 and -$4.43 worse in 2022 to 2026, triple +$8.86 and -$5.39, and with luck taken out t is 0.1 and -0.3. The hint above got no support on 250 new contracts. Details: desk/results/closest_kinds.md.
