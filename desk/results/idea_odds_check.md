# Does the daily idea tool pick winners? Not shown

2026-12-23. Code: desk/lab/strategies/idea_odds_check/check.py (real prices, 14 seconds) and false_take.py (made-up stocks, "false_take.py 200" takes about a minute). A check of a tool, not a strategy test, so it is not in the registry.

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
| Fairly priced, call or put | jumps 8% or 15% on earnings | 0% | 0% |
| Fairly priced, call or put | jumped 25% once, ten sessions ago | 0% | 0% |
| Fairly priced, call | wild for years, calm for 60 sessions | 24% | 0% |
| Fairly priced, put | wild for years, calm for 60 sessions | 25% | 0% |
| Fairly priced, call | wild for years, calm for 250 sessions | 4% | 0% |
| Fairly priced, call | calm for years, wild for 60 sessions | 0% | 0% |
| Too cheap, call | really moves at 45%, priced at 34% | 2% | 2% |
| Too cheap, call | really moves at 50%, priced at 34% | 42% | 28% |
| Too cheap, call | really moves at 60%, priced at 34% | 92% | 79% |

So TAKE means the option looks far too cheap for how the stock has moved. It does not mean the stock will go the right way.

## The changes made on 2026-12-23
1. Calm stocks. A separate checker found the first version liked stocks that used to be wild and have calmed down. Since then TAKE also needs all four averages above $0 after past moves are shrunk or stretched to today's volatility. That scaling had failed as a better forecast (the bar, set before running it: closer to the real average in both halves; calls 2018 to 2021 went from -$18.99 to -$11.88 against a real +$0.02, 2022 to 2026 from -$10.30 to -$11.95 against -$3.88). So it is only used to say SKIP more often, never to say TAKE more often. On its own it picked 15 calls that averaged +$19.93, seen after the fact and too few to trust.
2. Earnings jumps. The option being judged never covers a report, but the past windows did, and one big jump could make a stock look wild. Now past windows with a report in them are left out, and the usual moves skip report days and the single biggest day. In the made-up stocks those jumps had not caused a wrong TAKE. They had made the quoted odds too good by 1 to 2 points of hit rate and about $0.50 to $0.80 a trade.

## What it cannot say
Single stocks: no past option prices are saved for them. The daily log, desk/ideas.csv, is the real test. The ranking in tools/idea_candidates.py (usual moves against implied) only saves work. It has not been tested as a way to pick winners either.
