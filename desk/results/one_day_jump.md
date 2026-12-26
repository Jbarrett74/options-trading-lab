# One-day jumps in single stocks (2026-12-25)

Decision this was for: is there anything at the close, or in the opening gap, that says which call or put to buy for one day?

Answer: no. None of the 56 rules holds up. [Likely, modeled prices] A second agent rebuilt 20 of the rules blind from the plan and the raw prices, and got the same answer.

Spec: desk/specs/one_day_jump_2026-12-25.md, committed in f937d0f before any result. Code: desk/lab/strategies/one_day_jump/. All 56 rows: desk/results/one_day_jump_registry.csv. 155 heavily traded names, daily prices, design 2022-03 to 2024-12, holdout 2024-12-31 to 2026-12-21.

## What one day costs with no signal
Average per day in percent of the price paid, buying every name every morning, the wild day of each quarter left out.

| Trade | Design | Holdout |
|---|---|---|
| Call, sold the same day | -0.8 | -1.0 |
| Put, sold the same day | -1.5 | -1.4 |
| Call, up to 3 sessions | -2.7 | -1.8 |
| Put, up to 3 sessions | -5.6 | -5.6 |

Real trades cost more than this. The model charges the stock's past volatility, and a real option already charges for the day's expected move. Before costs the model's options average +2.6%, where a fair price would give about zero.

## The two that looked good, and why they do not count
Two rules passed as written: buy a call after a gap down of 0.75 daily standard deviations or more, and buy a put after such a gap up, both sold the same day.

| Rule | Version | Design | Holdout |
|---|---|---|---|
| Gap down, call | as written | +6.7%, t 6.5 | +4.2%, t 3.6 |
| Gap down, call | nothing left out | +2.8%, t 2.6 | +0.9%, t 0.8 |
| Gap up, put | as written | +5.0%, t 5.0 | +3.7%, t 3.8 |
| Gap up, put | nothing left out | +1.6%, t 1.6 | +0.7%, t 0.7 |

- **My mistake in the plan:** it left out each stock's wildest day of the quarter. That day is known only afterwards. A gap that kept running became the wildest day and was dropped, a gap that turned around stayed in. That made fading gaps look good.
- The blind agent found the same thing without being told. With coin-flip data and no edge at all, that rule made each of these two pass in 71% of 400 tries.
- Any later test must leave out only days that were known in advance, such as report dates.

## Chasing yesterday's move
| Rule, sold the same day | Design | Holdout |
|---|---|---|
| Put after a down day on twice the usual volume | +2.2%, t 1.8 | +1.2%, t 0.9 |
| Call after a day up 2 standard deviations | +1.7%, t 1.5 | +1.1%, t 0.8 |
| Call after an up day on twice the usual volume | +1.1%, t 0.9 | +2.0%, t 1.4 |

These are the best of the chase rules. They were above zero both times but far short of the bar (t 3, then 2). Real options also cost more right after days like that, and the model does not charge for it. So they are not an edge.

## What it changes
One-day ideas are picked for the size of the move against the price paid, not for direction, and go out as "no proven edge". The cheapest place for a one-day bet is an option with a 1 to 3 cent gap between bid and ask.
