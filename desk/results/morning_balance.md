# Does SPY come back to its morning balance price? (2026-12-27)

The user: "You should be looking at the equilibrium prices in the morning and everything."

**Answer: no level passes. Yesterday's close comes closest: price came back to it a few days in 100 more often than it went the same distance the other way, in all three periods. The gain is about 0.01% a trade, far too small to pay for an option.** [Certain about the numbers, Likely about the future]

Plan: desk/specs/morning_balance_2026-12-27.md, committed in 12a671e before any result. Code: desk/lab/strategies/morning_balance/run.py. A second agent wrote its own script from the plan alone and got the same 18 rows.

SPY 1-minute prices, 2005 to April 2026, 5,281 days that count. Everything is measured from 10:10am ET to the close. "Came back" is the share of days the price touched the level. "Other way" is the share of days it went the same distance in the other direction. With no pull the two are equal.

| Level | Period | Days | Came back | Other way | Gap in points | t | Average move | t |
|---|---|---|---|---|---|---|---|---|
| Today's open | 2005 to 2017 | 2,744 | 67.2% | 66.0% | +1.2 | 0.8 | -0.006% | -0.6 |
| | 2018 to 2022 | 1,084 | 64.7% | 67.1% | -2.4 | -1.1 | -0.020% | -1.1 |
| | 2023 to 2026 | 696 | 65.5% | 68.5% | -3.0 | -1.1 | +0.006% | 0.4 |
| Yesterday's close | 2005 to 2017 | 2,931 | 53.4% | 48.4% | +4.9 | 3.9 | +0.008% | 0.7 |
| | 2018 to 2022 | 1,143 | 46.5% | 43.4% | +3.1 | 1.5 | -0.002% | -0.1 |
| | 2023 to 2026 | 742 | 52.0% | 44.5% | +7.5 | 2.9 | +0.040% | 2.1 |
| Middle of yesterday's range | 2005 to 2017 | 3,000 | 44.9% | 41.5% | +3.4 | 2.7 | +0.001% | 0.1 |
| | 2018 to 2022 | 1,165 | 41.5% | 39.3% | +2.2 | 1.1 | +0.008% | 0.4 |
| | 2023 to 2026 | 767 | 43.0% | 37.9% | +5.1 | 2.1 | +0.042% | 2.1 |
| Average price paid today | 2005 to 2017 | 2,335 | 79.4% | 76.7% | +2.8 | 2.0 | +0.003% | 0.3 |
| | 2018 to 2022 | 928 | 77.4% | 77.9% | -0.5 | -0.2 | -0.016% | -1.0 |
| | 2023 to 2026 | 605 | 75.4% | 79.0% | -3.6 | -1.4 | -0.000% | -0.0 |
| Middle of today's range | 2005 to 2017 | 2,395 | 78.0% | 76.8% | +1.2 | 0.9 | +0.003% | 0.3 |
| | 2018 to 2022 | 973 | 77.2% | 77.6% | -0.4 | -0.2 | -0.009% | -0.5 |
| | 2023 to 2026 | 618 | 75.9% | 78.6% | -2.8 | -1.0 | -0.000% | -0.0 |
| Middle of the pre-market range | 2005 to 2017 | 2,765 | 66.3% | 64.4% | +1.8 | 1.3 | -0.004% | -0.4 |
| | 2018 to 2022 | 1,097 | 62.1% | 63.6% | -1.6 | -0.7 | -0.017% | -1.0 |
| | 2023 to 2026 | 689 | 60.2% | 63.3% | -3.0 | -1.1 | -0.017% | -0.8 |

- The bar was 5 points with t 3.0 in 2005 to 2017, then the same sign with t 2.0 in both later periods. Yesterday's close had 4.95 points, then t 1.5.
- So the daily report shows these levels and uses none of them as a target, an entry or a stop.
- The gamma flip, the walls and max pain cannot be tested this way, because old open interest is not saved anywhere here. They are followed day by day, 8 of 100 mornings so far.
- August 2016 is missing from the price file.
