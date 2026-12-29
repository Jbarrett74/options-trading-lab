# Cboe's other fear indexes: five rules, none holds (2026-12-28)

**Answer: no edge. One rule looked very good, 79% winners on 73 trades, and it fell short once my option prices were corrected. It gets one more try on days it has never seen, at real option prices.** [Certain about the numbers, Likely about the reason]

Plan: desk/specs/fear_indexes_2026-12-28.md, committed in 6fdc17f before any result, price correction added in 4059773 before it was computed. Code: desk/lab/strategies/fear_indexes/. Years up to 2017 only. 2018 and later were not opened.

One SPY call or put worth $55 today, sold at +50% or after 5 or 12 sessions. Dollars per $55 after costs.

| Rule | Buy | Trades | Won | Average | t | Same option on ordinary days | t against those | With the corrected price |
|---|---|---|---|---|---|---|---|---|
| F1 VIX closes back under VIX3M | call, 12 | 37 | 76% | +9.86 | 1.6 | +0.30 | 1.6 | +9.14, t 1.5 |
| F2 SKEW in the top tenth of its year | put, 12 | 149 | 58% | -6.24 | -1.9 | -12.21 | 1.8 | -5.83, t -1.7 |
| F3 VVIX high while VIX is low | put, 5 | 41 | 32% | -22.10 | -4.0 | -15.81 | -1.1 | -16.38, t -2.9 |
| F4 implied correlation in the lowest tenth | put, 12 | 69 | 42% | -19.21 | -3.8 | -14.57 | -1.0 | -18.91, t -3.7 |
| F5 options for 9 days dear against 30 days, VIX under VIX3M | call, 5 | 73 | 79% | +14.32 | 4.1 | +4.09 | 2.9 | **+11.32, t 2.95, against ordinary days t 1.83** |

The bar is t 3.0, and t 2.0 against ordinary days.

## Why F5 is out
- The price model knows VIX, the 30-day measure, and nothing about the next 9 days. F5 buys on exactly the days when the next 9 days are priced high. On 2,107 real closes of SPY calls the middle real price was 1.54 times the model's in the fifth of days with the highest VIX9D against VIX, and 0.95 times in the lowest fifth.
- With that corrected F5 misses two gates, both by a little. A miss is a miss here: among 568 rules without any edge, the best one would show a t of about 3.1 by luck.
- A second agent rebuilt F5 blind. Same 73 trades, +14.32, t 4.10. It named the same fault as the biggest one. With its own three fixes together (vol for 21 days from VIX9D and VIX, a cent of bid/ask gap and fees per contract, SPY's price at 9:35am instead of the open) it gets +6.33, t 1.49, and t 1.00 against ordinary days.
- 29% of F5's signal days have a Fed decision within five sessions, against 16% of all days. So part of it may be the old Fed drift, which failed on its own (fomc.md).

**Update 2026-12-29: F5 had its try at real prices and failed, t 0.45. It is closed. desk/results/f5_real.md**

## What changes
- No trade. Nothing here says when to buy.
- Next test, first line of desk/notes/idea_backlog.md: F5 on real closes from 2018 on, one version, one look.
- Any call rule that passes design in this engine goes through term.py before it is believed. No rule that passed before is affected, because none has.
