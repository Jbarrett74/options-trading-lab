# Event inside the window vs not, SPY 1-wide put spread 1.5% OTM, 8-session hold (2026-12-08)

Entries every trading day at 10:07am ET from 2022-01-12 to 2026-03-27 (first calendar event 2022-01-12). Debit fixed at today's conservative 0.37 + $0.08 fees. Strikes scaled to spot.

| Filter | Entries | Win rate | Full payoff | Avg P&L $ | t (n/8) | Avg abs move |
|---|---|---|---|---|---|---|
| All | 1055 | 22% | 21% | -15.37 | -4.30 | 2.16% |
| No FOMC or CPI in window | 480 | 21% | 21% | -15.96 | -3.04 | 1.94% |
| FOMC in window | 272 | 23% | 22% | -14.27 | -2.00 | 2.55% |
| CPI in window | 392 | 23% | 22% | -14.50 | -2.43 | 2.35% |
| FOMC and CPI both in window | 89 | 26% | 25% | -11.40 | -0.87 | 2.96% |
| Trend down, no event | 124 | 17% | 17% | -20.14 | -2.11 | 2.46% |
| Trend down, FOMC and CPI both | 19 | 37% | 37% | -0.24 | -0.01 | 3.32% |

Break-even win rate is about 37% (risk $37.08 to make $62.92). An edge needs a positive average with t above 2.
Caveat: event windows normally carry higher implied vol, so the real debit would have been above 0.37 there. Any advantage shown for event windows is an upper bound.
