# Does the daily idea tool pick winners? Not shown

2026-12-23. Code: desk/lab/strategies/idea_odds_check/check.py, about 20 seconds. A check of a tool, not a strategy test, so it is not in the registry.

The 234 past IWM and SPY options with real prices from desk/results/exit_rule.md (196 calls, 38 puts, 12/2017 to 10/2026), sold at +50% or 3 sessions before expiry. Each one was judged by tools/idea_odds.py with prices known on its entry day. Dollars are per $55 option.

## Answer
- TAKE came up once in 234, an IWM 312 call bought 8/27/2026. It lost. Expect SKIP on most days. [Likely]
- The ranking showed no skill. Calls: the half with better forecasts made -$5.30 on average, the worse half +$1.32 (rank correlation -0.13). Puts: -$11.13 against -$14.24 (+0.10). [Certain about the past, small sample for puts]
- The forecasts run gloomy:

| | Real average | Forecast | Tool's pricing on the path the fund really took |
|---|---|---|---|
| Calls, 196 | -$1.99, 60% sold | -$14.51 | -$3.79, 61% sold |
| Puts, 38 | -$12.68, 47% sold | -$22.48 | -$27.67, 32% sold |

- Calls: the pricing is close, so most of the gap is a market that moved and rose more than in the five years before each trade.
- Puts: the pricing itself is too gloomy. Implied volatility jumps when prices fall, and the tool holds it still. So the tool leans toward calls.

## One fix tried, not used
Scaling past moves by today's volatility. The bar, set before running it: closer to the real average in both halves. Calls 2018 to 2021 went from -$18.99 to -$12.14 (real +$0.02), 2022 to 2026 from -$10.30 to -$11.93 (real -$3.88). It failed. Its 14 TAKE calls averaged +$19.39, seen only after the fact and too few to trust. Worth another look on new data only.

## What it cannot say
Single stocks: no past option prices are saved for them. The daily log, desk/ideas.csv, is the real test.
