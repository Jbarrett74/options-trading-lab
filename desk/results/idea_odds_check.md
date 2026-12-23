# Does the daily idea tool pick winners? Not shown

2026-12-23. Code: desk/lab/strategies/idea_odds_check/check.py (real prices) and false_take.py (made-up stocks), under 30 seconds each. A check of a tool, not a strategy test, so it is not in the registry.

## Real prices
The 234 past IWM and SPY options from desk/results/exit_rule.md (196 calls, 38 puts, 12/2017 to 10/2026), sold at +50% or 3 sessions before expiry. Each one was judged by tools/idea_odds.py with prices known on its entry day. Dollars are per $55 option.

- The tool as it stands never said TAKE. The first version said it once, for an IWM 312 call bought 8/27/2026, which lost. Expect SKIP on most days. [Likely]
- The ranking showed no skill. Calls: the half with better forecasts made -$5.30 on average, the worse half +$1.32 (rank correlation -0.13). Puts: -$11.13 against -$14.24 (+0.10). [Certain about the past, small sample for puts]
- The forecasts run gloomy:

| | Real average | Forecast | Tool's pricing on the path the fund really took |
|---|---|---|---|
| Calls, 196 | -$1.99, 60% sold | -$14.51 | -$3.79, 61% sold |
| Puts, 38 | -$12.68, 47% sold | -$22.48 | -$27.67, 32% sold |

- Calls: the pricing is close, so most of the gap is a market that rose more than in the five years before each trade.
- Puts: the pricing itself is too gloomy. Implied volatility jumps when prices fall, and the tool holds it still. So the tool leans toward calls.

## Made-up stocks
Five years of random prices with no edge, 200 stocks per line. How often does the tool say TAKE?

| Option | Stock | First version | Now |
|---|---|---|---|
| Fairly priced, a true loser after costs | steady | 0% | 0% |
| Fairly priced, call | wild for years, calm for 60 sessions | 18% | 0% |
| Fairly priced, put | wild for years, calm for 60 sessions | 29% | 0% |
| Too cheap | really moves at 50%, priced at 34% | 40% | 24% |
| Too cheap | really moves at 60%, priced at 34% | 94% | 80% |

So TAKE means the option looks far too cheap for how the stock has moved. It does not mean the stock will go the right way.

## The change made
A separate checker found the calm-stock mistake on 2026-12-23. Since then TAKE also needs all four averages above $0 after past moves are shrunk or stretched to today's volatility. That scaling had failed as a better forecast (the bar, set before running it: closer to the real average in both halves; calls 2018 to 2021 went from -$18.99 to -$12.14 against a real +$0.02, 2022 to 2026 from -$10.30 to -$11.93 against -$3.88). So it is only used to say SKIP more often, never to say TAKE more often. On its own it picked 14 calls that averaged +$19.39, seen after the fact and too few to trust.

## What it cannot say
Single stocks: no past option prices are saved for them. The daily log, desk/ideas.csv, is the real test.
