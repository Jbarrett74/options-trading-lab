# After a calm stretch, on names it was never tried on (plan, 2026-12-28)

Written before any result. Seen before this plan: how often each version fires (counts of days, no results), and test 5 of desk/results/closest_kinds.md, which read the same price and volatility files for other rules.

**Question:** does it pay to buy options after a stock has been calm for 30 sessions?

**Why this one:** M8 of batch1221 did it on SPY from 2010 to 2017. It is the only idea that clearly beat the same trade on every day (+13.33 a trade, t 3.1), and it still lost $1.30. It rests on 31 expiries of one fund, with modeled option prices. First line of the queue in desk/notes/idea_backlog.md.

**What is known already and could mislead:** 2011 to 2017 an ordinary day lost 8.69 per $55 over all names. C1, buying when the last sessions were at least as wild as implied, did 1.69 worse than ordinary days there. This idea sits near the opposite end of C1, so a small plus against ordinary days would not be news.

## Data
- desk/lab/strategies/cheap_options/closes.csv.gz (Robinhood daily closes, split-adjusted) and implied.csv.gz (Cboe 30-day implied volatility indexes), to 2026-12-24.
- Names: QQQ, IWM, DIA, AAPL, AMZN, GOOGL, GS, IBM, EEM, EWZ, GDX, SLV, GLD, USO, FXI, TLT, HYG. SPY is printed for information only, because M8 was found on it.

## Calm
Implied daily move = implied index / 100 / square root of 252. A day's move is the log change from close to close, without its sign.
- Usual: the move is no larger than 1.0 times the average implied daily move of the 756 sessions before that day (at least 504). This copies M8: its 1% was about SPY's usual implied move in those years.
- Expected: the move is no larger than 1.5 times the implied daily move of the evening before.
- A buy day is a day that ends 30 calm sessions in a row, itself included. Every such day counts.

To the end of 2017 "usual" fires on 4.7% of days (984 buys, 16 names, 17 quarters) and "expected" on 11.7% (3,437 buys, 17 names, 32 quarters).

## The trade
At the close of the buy day, one call and one put at the stock's price with 30 calendar days left, half the money in each. No direction is needed.

| | Calm | Sold |
|---|---|---|
| Z1 | usual | held to the end, 21 sessions |
| Z2 | usual | at the close 10 sessions later, 16 calendar days left, priced at that day's implied index |
| Z3 | expected | held to the end, 21 sessions |
| Z4 | expected | at the close 10 sessions later, as in Z2 |

- M8 used options with 10 sessions left. No 10-day implied volatility is on file, so Z2 and Z4 are the nearest thing. They also earn from a rise in implied volatility, which held trades do not.
- Price: Black-Scholes at the index value, no rates. Costs: 2.65% of the price paid (hard 4%), and for Z2 and Z4 the same share again of what it sells for. Result in dollars per $55.
- The indexes run a little above the at-the-money level, so all results are a few percent too low, ordinary days as well. The comparison with ordinary days is the fair part.
- Ordinary days: every session of the same name in the same period on which the same trade can be priced and the calm rule can be judged, buy day or not. Extra = result minus that average, both before costs.

## Pass bar
Design is 2011 to 2017. All of these are needed:
1. At least 100 buys in at least 10 calendar quarters.
2. Average above zero at normal and at hard costs.
3. t of 3.0 or more, grouped by calendar quarter.
4. Extra above zero with t of 2.0 or more.
5. Extra larger than in 95% of 1,000 copies of the signal moved in time (all names moved by the same random number of sessions, 40 or more, wrapping around inside the period). This keeps the clustering that a t can miss.
6. Extra above zero without QQQ, IWM and DIA, which move with SPY in the years M8 was found.

Validation (2018 to 2022) and then the holdout (from 2023) are opened only for a version that passes design. A pass still needs real option prices, a rebuild by a second agent and 20 paper trades.

## What each outcome means
- Pass: next stage.
- Points 4, 5 and 6 hold and point 2 or 3 does not: M8's finding is real and too small to pay for the options. Logged as a hint. Later years stay closed for a later plan.
- Otherwise: M8 was SPY in one stretch of years. The calm-stretch idea is closed and no more versions are run.

## Checks before the result is read
- A cheating rule that knows the coming swings (lowest 20% of implied against the volatility of the holding time) must gain far above ordinary days, for both holding times.
- A random 20% of days must show an extra near zero.
- For the 10-session sale, an option sold on the day it was bought must return its price before costs.

## Amendment 1, 2026-12-28, after the first run
A fault in the source data, not in the rule. Cboe's file for VXHYG holds -19,738,470 on 2017-10-30. It made one HYG trade in Z2 lose 200 times what it cost, and it spoiled HYG's usual level for the three years after. Index values at or below zero are now left out, as test 5 already did for option prices. Nothing else changes, and all four versions had failed before the fix.

For information only, the four are also run without index values that differ by more than 1.6 times from the middle of the five days around them (for example 5.13 for AMZN on 2017-03-13, after 16.16 the day before).

The counts of buy days given above, 984 and 3,437, still had the fault in them: it made about 30 HYG days count as calm. The right ones are 954 and 3,433.
