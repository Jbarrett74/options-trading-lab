# Buying an option ahead of an earnings report (2026-12-27)

Decisions this was for: may the daily idea buy an option before a report and sell it at the last close before the report? Should the rule "never hold through a report" stay?

**Answer: no new trade type, and the rule stays.** None of the 12 versions passes. One came close, a call bought two weeks before the report, but most of what it made came from a rising market in those weeks and not from the reports. [Likely]

Plan: desk/specs/batch_2026-12-27.md, committed in cbe750a before any result. The script was fixed in 7104fe2 and the pass table in 03af3f9, both before the 2026 prices were read. Code and prices: desk/lab/strategies/earnings_run/. Real daily closes of expired options from Robinhood, 30 large stocks fixed by their 2018 trading volume, 240 reports from 2025-01-15 to 2026-12-17.

## Results
Dollars for each $55 option, after costs. t is clustered by the week of the sale. 2025 decided what went on: average above zero at both cost levels and t of at least 1.0. Only E1 did.

| | Bought | Sold | Option | 2025 | t | Both years | t | Verdict |
|---|---|---|---|---|---|---|---|---|
| E1 | two weeks before | last close before | call | +6.92 | 1.6 | +9.61 | 2.4 | fail, t under 3 |
| E2 | two weeks before | last close before | put | -9.94 | -1.4 | -11.25 | -2.7 | stopped in 2025 |
| E3 | two weeks before | last close before | both | -1.19 | -0.5 | -0.60 | -0.4 | stopped in 2025 |
| E10 | two weeks before | last close before | with the trend | +0.02 | 0.0 | +1.33 | 0.4 | stopped in 2025 |
| E4 | one week before | last close before | call | +3.32 | 0.97 | +3.45 | 1.2 | stopped in 2025 |
| E5 | one week before | last close before | put | -12.51 | -4.6 | -9.57 | -4.1 | stopped in 2025 |
| E6 | one week before | last close before | both | -2.50 | -2.4 | -2.43 | -2.3 | stopped in 2025 |
| E11 | one week before | last close before | with the trend | -2.19 | -0.7 | -2.75 | -1.2 | stopped in 2025 |
| E7 | last close before | first close after | call | -5.94 | -1.1 | -7.76 | -1.8 | stopped in 2025 |
| E8 | last close before | first close after | put | -12.04 | -2.6 | -4.28 | -1.1 | stopped in 2025 |
| E9 | last close before | first close after | both | -4.89 | -1.9 | -1.51 | -0.8 | stopped in 2025 |
| E12 | last close before | first close after | with the trend | -6.55 | -1.2 | -5.19 | -1.2 | stopped in 2025 |

The "both years" figures of the eleven stopped versions are shown for information only.

## E1 against the pass bar
| Bar | Result | |
|---|---|---|
| January to June 2026 above zero | +24.49 (49 trades) | yes |
| July to December 2026 above zero | +0.89 (52 trades) | yes, barely |
| Above zero at 1.5 times the costs | +8.77 | yes |
| At least 100 trades | 203 | yes |
| Beats the put on the same days by t 2 | t 2.8 | yes |
| t of at least 3.0 | 2.38 | **no** |

With 12 versions tried, a best t of 2.4 turns up by luck alone roughly one time in ten.

## Why it does not count as an edge (looked at after the result, why.py)
- In the ten sessions before a report the stocks rose 1.70% on average, and SPY rose 1.00% in the same weeks. In all other ten-session windows it was 0.67% and 0.24%. With SPY taken out, the stocks did only 0.27% better before a report than at other times (t 0.67).
- The call and the put together lost a little (E3). So there was no gain from option prices rising toward the report, only from direction.
- 203 trades fall in 72 weeks, and the best five weeks made two thirds of the money. The last quarter lost $7 a trade.
- It would not fit the limits. The middle price of these calls is 6.77, so $677 a contract. Only 2 of 206 cost 0.59 or less.

## Holding through the report
Call and put together were worth exactly what they cost before costs (E9, $0.00 over 240 reports) and lost $1.51 per $55 after. So the options price the size of the jump about right. Either side alone lost more. The rule "never hold through a report" stays.

## Data checks
- Call minus put against stock minus strike on day 10: middle gap 0.2 to 0.3% of the stock price, one of 213 reports over the 2% limit (dropped).
- Last close against the value at expiry: 153 of 476 contracts are further off than the planned 5 cents or 1%, so the plan's check failed as written. The gaps are small, 0.03% of the stock price in the middle and about 0.25% at the 90th percentile, because the option and the stock stop trading at slightly different moments. Six contracts are off by 1 to 2%. No wrong contract was found.
- 27 of 240 reports have no option price on day 10, because that strike was listed later. 7 more were dropped there for a placeholder price of 0.01, and 2 to 4 on each of the other days. That rule was added while checking the data, before any profit was computed.
- **The 37 reports missing from E1 were worse ones:** their stocks rose 0.12% on average, against 1.99% for the 203 that were counted. So the true E1 is weaker than the table says.
- Three sales were dropped for a stale price. Filled in from the other option, the average is +9.59 and t 2.38, no change.
- Robinhood's closes are last trades or midpoints, not quotes. The costs above are mild for options under $1.

## What would reopen it
Nothing to do by hand. After the January and February 2027 reports, pull the same contracts for the same 30 stocks and rerun the script. At the same average it would take about 120 more reports, a year, to reach t 3.
