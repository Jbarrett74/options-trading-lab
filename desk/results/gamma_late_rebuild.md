<!-- Written by a second agent from the spec alone, 2026-12-22, data through 2022 only. Saved unedited below this line. Files named in it were scratch files and are not kept. -->
# gamma_late window L: option P&L rebuilt, 2011-05-03 to 2022-12-31

Dollars per contract after costs. In brackets: the lower of the plain and the month-grouped t. Nothing after 2022-12-31 was read.

## Result

| variant | period | n | mean P&L | plain t | month t | mean at costs x1.5 | mirror mean | win rate | median |
|---|---|---|---|---|---|---|---|---|---|
| L-N | 2011-2017 | 62 | +8.81 | +1.83 | +1.97 | +7.36 | -3.29 | 50% | +0.42 |
| L-N | 2018-2022 | 154 | +5.67 | +1.81 | +1.67 | +4.19 | -2.05 | 44% | -3.58 |
| L-N | both | 216 | +6.57 | +2.51 | +2.41 | +5.10 | -2.41 | 45% | -2.08 |
| L-Q | 2011-2017 | 166 | +6.00 | +2.45 | +2.24 | +4.92 | -5.66 | 43% | -2.08 |
| L-Q | 2018-2022 | 219 | +5.06 | +1.53 | +1.25 | +3.70 | +0.01 | 40% | -6.08 |
| L-Q | both | 385 | +5.47 | +2.53 | +2.14 | +4.23 | -2.44 | 41% | -4.08 |
| L-P | 2011-2017 | 506 | +0.50 | +0.48 | +0.46 | -0.63 | -3.79 | 39% | -4.08 |
| L-P | 2018-2022 | 432 | -1.73 | -1.79 | -1.55 | -2.93 | -1.70 | 38% | -5.08 |
| L-P | both | 938 | -0.53 | -0.73 | -0.67 | -1.69 | -2.83 | 38% | -5.08 |

2011-2022 against the mirror: L-N +8.98 (+2.07), L-Q +7.90 (+2.10). Against the control L-P: L-N +7.10 (+2.58), L-Q +5.99 (+2.35).

## What weakens it most, worst first

1. **The profit rests on volatility the model does not charge for.** Buying in a random direction on the same days also makes money here (+2.08 (+1.58) L-N, +1.51 (+1.35) L-Q, against -1.68 (-6.12) in the control). With option prices that make a random-direction buy fair at mid, the rule nets -0.07 (-0.03) for L-N and -0.11 (-0.05) for L-Q (that takes 11.5% and 10.8% of a session's variance in the last half hour). The model gives 15:30 to 16:00 4.2% of a session's variance. Sessions in 2011-2017 averaged 6.6%, low-gamma trigger days 14.8% (L-N) and 14.5% (L-Q). Charging only the all-session 6.6% already gives L-N +4.17 (+1.66), L-Q +3.41 (+1.39). Whether real 15:30 prices charged for it: not found, there are no intraday option prices for these years.
2. **Real prices point the same way, on little data.** Near the money, real one-session closes needed 1.17x the model's volatility on the 4 low-gamma dates and 0.96x on the other 20 (0.97x on the 7 of those with VIX 18 to 26). At 1.17x the rule makes L-N +2.07 (+1.11), L-Q +1.63 (+0.91). No real close through 2022 has VIX above 25.6, yet 64% of L-N and 37% of L-Q entries do.
3. **Nothing since 2021.** 2011-2020: L-N +10.37 (+2.77), L-Q +8.21 (+2.58). 2021-2022: L-N +0.82 (+0.25) on 86 trades, L-Q -2.45 (-0.90) on 99. The paper behind the rule was published in 2021.
4. **A few trades carry it.** Without the best 5: L-N +2.35 (+1.26), L-Q +2.23 (+1.42). Without the best 10: L-N +0.14 (+0.09), L-Q +0.51 (+0.34). Long options always lean on big winners, but here the best ten are 98% (L-N) and 91% (L-Q) of the profit.
5. **The last five minutes.** Selling at 15:55 instead of the last bar: L-N +2.75 (+1.45), L-Q +2.71 (+1.54).
6. **Volatility 15% higher at both ends** under the $0.59 limit: L-N +2.44 (+1.27), L-Q +2.12 (+1.10).
7. **L-N earns only on calls.** Up triggers +12.00 (+2.56) (n=119), down triggers -0.10 (-0.04) (n=97). The hedging story predicts both.
8. **L-Q already breaks the spec's $400 drawdown gate**: $471 by 2022 at one contract (L-N $194).
9. **L-Q's best trade is mostly model error.** 2018-02-05 made +475 with VIX estimated at 19 to 21. VIX closed at 37.3. With that level at both ends it makes +120. VIX at 15:30 that day: not found.

What does not hurt it: the official close, gamma one more session old (L-N loses some, L-Q almost nothing), comparison with days of similar VIX and |r| (section d). Entering 5 to 10 minutes late takes 22% to 31% off L-N and 25% to 46% off L-Q.

## All attacks, 2011-2022

| test | L-N mean (t), n | change | L-Q mean (t), n | change | L-P mean (t) |
|---|---|---|---|---|---|
| Base | +6.57 (+2.41), n=216 |  | +5.47 (+2.14), n=385 |  | -0.53 (-0.67) |
| (a) signal 15:25, entry 15:35 | +4.66 (+1.71), n=213 | -1.91 | +3.98 (+1.88), n=379 | -1.48 | -0.35 (-0.48) |
| (a) signal 15:25, entry 15:40 | +4.51 (+2.06), n=213 | -2.06 | +2.94 (+1.78), n=379 | -2.53 | -0.34 (-0.51) |
| (a) signal 15:30, entry 15:35 | +5.15 (+1.96), n=216 | -1.42 | +4.09 (+1.92), n=385 | -1.38 | -0.39 (-0.55) |
| (a) signal 15:30, entry 15:40 | +4.72 (+2.17), n=216 | -1.85 | +2.94 (+1.77), n=385 | -2.53 | -0.43 (-0.67) |
| (b) exit 15:55 | +2.75 (+1.45), n=216 | -3.82 | +2.71 (+1.54), n=385 | -2.75 | -2.45 (-4.16) |
| (b) exit at the official daily close | +6.26 (+2.42), n=216 | -0.31 | +5.47 (+2.14), n=385 | +0.01 | -0.26 (-0.33) |
| (c) gamma from two sessions back | +5.06 (+1.90), n=225 | -1.51 | +5.10 (+2.46), n=386 | -0.37 | -0.32 (-0.34) |
| (e) volatility +15% at both ends, strike re-picked under $0.59 | +2.44 (+1.27), n=216 | -4.13 | +2.12 (+1.10), n=385 | -3.35 | -1.74 (-2.59) |
| (e) volatility +15% at both ends, same strike (ask then averages $0.78, over the $0.59 limit) | +7.79 (+2.22), n=216 | +1.22 | +5.97 (+1.98), n=385 | +0.50 | -0.96 (-1.03) |
| (h) last half hour charged at 6.6% of a session, not 4.2% | +4.17 (+1.66), n=216 | -2.40 | +3.41 (+1.39), n=385 | -2.05 | -2.08 (-2.66) |
| (i) the day's real VIX close sets the level at both ends | +6.17 (+2.36), n=216 | -0.40 | +3.95 (+1.96), n=385 | -1.51 | -0.86 (-1.12) |
| (j) half spread of max($0.02, 5% of mid) per side | +2.99 (+1.20), n=216 | -3.57 | +1.95 (+0.81), n=385 | -3.52 | -3.61 (-4.85) |
| (k) smile held flat beyond the range of real prices | +6.25 (+2.06), n=216 | -0.31 | +5.29 (+2.00), n=385 | -0.18 | -0.52 (-0.66) |
| (l) only days whose next-session expiry really existed [Likely, listing dates from memory] | +5.83 (+1.48), n=109 | -0.74 | +4.17 (+1.38), n=163 | -1.30 | -2.34 (-2.21) |

## (d) Matched on previous VIX close and |r|

Each low-gamma day against every control day (L-P) inside both limits, at least 3 of them.

| variant | VIX / size of r within | matched | low-gamma P&L | matched control P&L | difference (t) | difference in signed SPY move, bps (t) |
|---|---|---|---|---|---|---|
| L-N | 10% / 25% | 190 of 216 | +5.72 | -2.24 | +7.96 (+3.03) | +4.90 (+1.25) |
| L-N | 15% / 35% | 197 of 216 | +6.33 | -1.47 | +7.80 (+2.89) | +2.93 (+0.69) |
| L-N | 20% / 50% | 199 of 216 | +6.02 | -1.44 | +7.46 (+2.80) | +1.18 (+0.26) |
| L-Q | 10% / 25% | 357 of 385 | +4.88 | -1.48 | +6.36 (+2.37) | +3.12 (+1.13) |
| L-Q | 15% / 35% | 364 of 385 | +5.42 | -1.15 | +6.57 (+2.47) | +2.84 (+0.97) |
| L-Q | 20% / 50% | 366 of 385 | +5.26 | -1.23 | +6.49 (+2.47) | +1.98 (+0.65) |

Regression at equal VIX and |r|, effect of low gamma (month-grouped t):

| variant | P&L | signed SPY move, bps | size of the move |
|---|---|---|---|
| L-N | +6.62 (+2.77) | +1.25 (+0.37) | +45% (+3.66) |
| L-Q | +5.41 (+2.13) | +1.08 (+0.42) | +18% (+2.19) |

So low gamma does beat similar days, through bigger moves. Better direction is not shown.

## Volatility or direction, 2011-2022

At mid prices: volatility part = (trade + mirror) / 2, direction part = (trade - mirror) / 2.

| variant | net mean | volatility part (t) | direction part (t) | costs | random direction, net (t) |
|---|---|---|---|---|---|
| L-N | +6.57 | +5.93 (+4.32) | +4.52 (+2.08) | -3.88 | +2.08 (+1.58) |
| L-Q | +5.47 | +5.06 (+4.34) | +3.97 (+2.10) | -3.57 | +1.51 (+1.35) |
| L-P | -0.53 | +1.57 (+5.97) | +1.15 (+1.61) | -3.26 | -1.68 (-6.12) |

## (f) Best trades removed

| variant | period | all | best 1 | best 3 | best 5 | best 10 |
|---|---|---|---|---|---|---|
| L-N | both | +6.57 (+2.41) | +5.59 (+2.18) | +3.84 (+1.81) | +2.35 (+1.26) | +0.14 (+0.09) |
| L-N | 2018-2022 | +5.67 (+1.67) | +4.36 (+1.53) | +2.13 (+0.88) | +0.34 (+0.16) | -2.22 (-1.17) |
| L-Q | both | +5.47 (+2.14) | +4.24 (+2.11) | +3.16 (+1.85) | +2.23 (+1.42) | +0.51 (+0.34) |
| L-Q | 2018-2022 | +5.06 (+1.25) | +2.91 (+0.99) | +1.14 (+0.49) | -0.46 (-0.22) | -3.12 (-1.59) |

## (g) By year: n / mean / total

| year | L-N | L-Q | L-P |
|---|---|---|---|
| 2011 | 22 / +9.37 / +206 | 14 / +22.56 / +316 | 93 / +0.16 / +15 |
| 2012 | 6 / +20.09 / +121 | 13 / +20.46 / +266 | 94 / -0.24 / -23 |
| 2013 | 1 / +24.92 / +25 | 15 / -0.61 / -9 | 83 / +8.96 / +743 |
| 2014 | 3 / -5.41 / -16 | 28 / +7.63 / +214 | 68 / -0.84 / -57 |
| 2015 | 14 / +12.63 / +177 | 63 / +4.73 / +298 | 60 / -2.56 / -154 |
| 2016 | 16 / +2.11 / +34 | 24 / -0.58 / -14 | 71 / -3.28 / -233 |
| 2017 | 0 | 9 / -8.30 / -75 | 37 / -1.05 / -39 |
| 2018 | 26 / +7.27 / +189 | 62 / +15.40 / +955 | 62 / -1.16 / -72 |
| 2019 | 14 / +7.56 / +106 | 19 / +3.45 / +65 | 90 / -2.95 / -265 |
| 2020 | 28 / +18.13 / +508 | 39 / +8.48 / +331 | 114 / -2.15 / -245 |
| 2021 | 13 / -0.46 / -6 | 32 / -5.49 / -176 | 77 / -3.40 / -262 |
| 2022 | 73 / +1.04 / +76 | 67 / -1.01 / -67 | 89 / +1.09 / +97 |

## $1,000 at one contract

Real order through 2022, then 1,000 bootstrap paths of the 2018-2022 trades. Both inherit the pricing problem above.

| variant | worst drawdown | low on | paths that can no longer trade | median end | paths with drawdown over $400 |
|---|---|---|---|---|---|
| L-N | $194 | 2022-01-24 | 0.0% | $1858 | 7% |
| L-Q | $471 | 2022-10-17 | 0.1% | $2044 | 32% |

## Information not available at 15:30

- The signal is clean: price through 15:29, gamma and VIX from the session before. But it buys at the first 15:30 print, with no time to react.
- The option model is not: the spec says it was fitted on real prices from 2018 to 2026, so every trade here is priced with later data.
- Whether the gamma vendor revised or back-filled old rows: not found.
- The 0.50% threshold was set with trigger counts of all periods in view (the spec says so), not outcomes.

## Choices and data notes

- "First strike out of the money" is measured from scaled SPY, not the forward. The first strike was cheap enough on 1 of 1349 days, and using the forward changes no trade. A strike was found every day.
- Exit at 15:55 is the close of the last bar starting before it. Later entries and earlier exits adjust the time left.
- Costs x1.5 scale the half-width floors too. The $0.02 floor is checked against the VIX estimate at entry and at exit separately.
- Low gamma (Q) uses the interpolated 20th percentile, as in results.md. Counts match the spec for 2011-2017 and 2018-2022.
- August 2016 has no minute bars (23 sessions, not found). None was a low-gamma day.
- Previous VIX equal to the one before it (possible forward fill): 1 L-N and 2 L-Q triggers. Dropping them changes nothing.
- Eight variants in this family and 336 in the desk registries (STATUS.md) make a t near 2.4 easy to reach by luck.
- Win rate is under 50% and returns are strongly skewed, so plain t-stats are rough.
