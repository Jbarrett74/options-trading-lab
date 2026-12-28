# Does SPY come back to its morning balance price? (plan, written 2026-12-27 before any result)

User, 2026-12-27: "You should be looking at the equilibrium prices in the morning and everything." Claude's reading: price levels known in the morning where buying and selling are said to balance, so that price is pulled back to them.

Decision this settles: may the daily report use such a level as a target, an entry or a stop for a one-day trade? If no level passes, they are shown on the dashboard for information only.

Checked first with `tools/tested.py`: no earlier test of a midpoint, an average price or an opening price as a target on SPY itself.

## Data
- backtests/spy_1min/data/candles_1m.csv.gz. Times are US Eastern. Sort by time, keep one row per timestamp (desk/notes/data_quality.md).
- Regular session: bars stamped 09:30 to 15:59. A day counts if it has at least 380 of the 390 regular bars and both a 09:30 and a 15:59 bar. This drops half days. The day before must be the previous day in the file that counts, and no more than 5 calendar days earlier.
- Periods: design 2005 to 2017, validation 2018 to 2022, holdout 2023 to the end of the file (2026-04-09).

## Levels, all known at 10:10am
P is the close of the bar stamped 10:09.
- E1 today's open (open of the 09:30 bar)
- E2 yesterday's close (close of the 15:59 bar)
- E3 middle of yesterday's regular range (highest high and lowest low)
- E4 average price paid today: sum of (high + low + close) / 3 x volume over 09:30 to 10:09, divided by the volume
- E5 middle of today's range from 09:30 to 10:09
- E6 middle of the pre-market range: highest and lowest close of the bars stamped 08:00 to 09:29, at least 30 bars needed

The gamma flip, the walls and max pain need past open interest, which nobody here has. They are only followed day by day (desk/lab/gamma), 8 mornings so far.

## Measure
- Days with a distance |P - L| under 0.05% of P are skipped, because the price is already there.
- Touched: a bar stamped 10:10 to 15:59 has low <= L <= high.
- The mirror: M = 2P - L, the same distance on the other side. Touched in the same way. If nothing pulls the price, both are touched equally often.
- Result per level and period: days, share touched, share of the mirror touched, the difference in points, and t of the daily difference (touched minus mirror touched, mean over its standard error).
- Second line, information only: trade SPY from P towards L at 10:10 and get out at L or at the 15:59 close. Average move in percent, before any cost.

## Pass
Six levels, one family. A level is useful only if the difference is at least 5 points with t >= 3.0 in design, and has the same sign with t >= 2.0 in validation and again in holdout. Validation is opened for every level because the numbers are shown to the user as they are, but only a level that passed design can pass at all. A pass would only make it worth testing on options, never tradable by itself.
