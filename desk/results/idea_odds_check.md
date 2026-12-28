# Does the daily idea tool pick winners? Not shown

2026-12-23, numbers updated on 2026-12-24 after two fixes. Code in desk/lab/strategies/idea_odds_check: check.py (real prices, 14 seconds), false_take.py (made-up stocks, "false_take.py 200" takes about a minute) and quiet_week.py (2 seconds). A check of a tool, not a strategy test, so it is not in the registry.

## Real prices
The 234 past IWM and SPY options from desk/results/exit_rule.md (196 calls, 38 puts, 12/2017 to 10/2026), sold at +50% or 3 sessions before expiry. Each one was judged by tools/idea_odds.py with prices known on its entry day. Dollars are per $55 option.

- The tool as it stands never said TAKE. The first version said it once, for an IWM 312 call bought 8/27/2026, which lost. Expect SKIP on most days. [Likely]
- The ranking showed no skill. Calls: the half with better forecasts made -$4.46 on average, the worse half +$0.48 (rank correlation -0.11). Puts: -$6.90 against -$18.47 (+0.14). [Certain about the past, small sample for puts]
- The forecasts run gloomy:

| | Real average | Forecast | Tool's pricing on the path the fund really took |
|---|---|---|---|
| Calls, 196 | -$1.99, 60% sold | -$15.37 | -$3.79, 61% sold |
| Puts, 38 | -$12.68, 47% sold | -$23.48 | -$27.67, 32% sold |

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
| Too cheap, call | really moves at 45%, priced at 34% | 2% | 0% |
| Too cheap, call | really moves at 50%, priced at 34% | 42% | 14% |
| Too cheap, call | really moves at 60%, priced at 34% | 92% | 78% |

So TAKE means the option looks far too cheap for how the stock has moved. It does not mean the stock will go the right way.

## The changes made on 2026-12-23
1. Calm stocks. A separate checker found the first version liked stocks that used to be wild and have calmed down. Since then TAKE also needs all four averages above $0 after past moves are shrunk or stretched to today's volatility. That scaling had failed as a better forecast (the bar, set before running it: closer to the real average in both halves; calls 2018 to 2021 went from -$18.99 to -$11.88 against a real +$0.02, 2022 to 2026 from -$10.30 to -$11.95 against -$3.88). So it is only used to say SKIP more often, never to say TAKE more often. On its own it picked 15 calls that averaged +$19.93, seen after the fact and too few to trust.
2. Earnings jumps. The option being judged never covers a report, but the past windows did, and one big jump could make a stock look wild. Now past windows with a report in them are left out, and the usual moves skip report days and the single biggest day. In the made-up stocks those jumps had not caused a wrong TAKE. They had made the quoted odds too good by 1 to 2 points of hit rate and about $0.50 to $0.80 a trade.

## The changes made on 2026-12-24
Both make TAKE harder. Every answer so far was SKIP, so no trade rested on the old numbers.
3. Calls on jumpy stocks looked too good. "No drift" took out the average log move, which still lets the average price rise by half the variance, about 11% a year for a stock that moves at 47%. On the NU 13 call exp 2/19 at 0.98 that was worth about $20 a contract. A separate checker's own program got 65% and +$4 where the tool said 76% and +$21, and that is how it was found. Now a call's average price stays flat. Puts keep the old version, because for them it is the harder one. The made-up stocks had not shown it, because there the costs were bigger than the error.
4. The quiet Christmas week. On 84 stocks and funds, 2022 to 2025, daily moves in the five sessions after 12/23 were 62% to 65% of usual, and normal again after that. The checker got 64% for 12/28 to 12/31 (82, 60, 66 and 51% by year). The tool now counts sessions from 12/24 to 12/31 at 65%.

## The changes made on 2026-12-26
5. Dividends. The tool ignored them, so a call on a stock about to pay one looked too cheap and too likely to win. BMY 57 call exp 1/8 at 0.48/0.61, with $0.635 coming off the price on 12/31: implied moves 16% became 21%, and the chance of +50% at today's volatility fell from about 60% to about 47%. The payment now comes out of the stock price first, from the saved get_equity_fundamentals pull. Older ideas in desk/ideas.csv (NU, RIG) pay none before expiry as far as the saved pulls show.
6. Trades sold the same day. The tool could only judge a sale from the next session on. With "sell_by" set to today it now counts the part of a normal daily move that usually comes after that time of day: 73% at 10:10am, 40% at 1pm, 27% at 3pm. The share from open to close (83%) is measured on 155 stocks over three years, the fall during the day on SPY 5-minute bars from April to December 2026. It has not been checked against real one-day option trades.

Longer options (about 35 sessions): on 260 made-up stocks with fair prices the tool never said TAKE, before these fixes. On real stocks the checker found luck is common: with fairly priced options, about 8 of 34 stocks at a time showed past averages as good as NU's, and they did no better afterwards.

## Found on 2026-12-28, not changed
7. Weekends. The tool counts calendar days, so it takes three days of time value off over a weekend. Real prices take little more than one weeknight's worth. The first fix missed its own bar on large stocks and is not in. On that day's 17 options it would have changed no answer, and the averages of the best four by 19 to 44 cents (desk/results/weekend.md).

## What it cannot say
Single stocks: no past option prices are saved for them. The daily log, desk/ideas.csv, is the real test. tools/idea_candidates.py used to put first the stocks that moved most against what their options implied. That was tested on 2026-12-27 on 18 names since 2011 and did not find better buys, so the cut was dropped (desk/results/closest_kinds.md, test 5). This tool still asks for it before a TAKE, where it can only make TAKE rarer.
