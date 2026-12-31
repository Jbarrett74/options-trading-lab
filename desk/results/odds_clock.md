# The odds tool now counts market days (2026-12-30)

**Answer: the tool charged options for weekends that real prices barely charge for. A day without a session now counts 0.2 of a market day. It makes the averages about $1 to $4 a trade less bad on the two-week ideas of 12/30 and changes no verdict.** It is a better ruler, not an edge. [Certain about the numbers, Likely that it holds in the future]

Plan: desk/specs/odds_clock2_2026-12-30.md, pushed in 6bb2003 before any price was pulled. Code: desk/lab/strategies/weekend/pick2.py and clock2.py.

Real closes of 40 expired call and put pairs on 20 large stocks, 2023 and 2024, never looked at here before. 758 daily steps on 166 dates, 40 of them weekends. Gap = real minus modelled price, weekend against weeknight, in percent of the option's price. Zero is right.

| | Calendar days (old) | t | w 0.2 (new) | t | Gone |
|---|---|---|---|---|---|
| All | +3.47 | 5.9 | +0.38 | 0.9 | 89% (needed 75%) |
| 2023 | +3.37 | 4.2 | +0.27 | 0.5 | 92% |
| 2024 | +3.58 | 4.1 | +0.50 | 0.7 | 86% |
| Without the 10 most extreme dates | +3.25 | 6.0 | +0.27 | 0.7 | 92% |

The other checks of the plan:
- On 234 real SPY and IWM options the tool's price on the path the fund really took, against the real result per $55: calls -0.02 against -1.99 real (it was -3.79), puts -20.82 against -12.68 (it was -27.67). Calls are 17 cents further off than before, inside the $2 allowed, and puts $6.85 closer.
- On 1,100 made-up stocks with fairly priced options it still never says TAKE. On options that really are too cheap it finds more: 28% instead of 11% when the stock moves at 50%, 83% instead of 76% at 60%.
- A second agent, from the plans and the saved prices alone, got the same two gaps, t values and counts. Its odds for the Petrobras 17 call on the new clock, with report days left in: 56.3% and -$2.73 over all years, 49.5% and -$5.07 over three. The tool, set the same way: 56.7% and -$2.61, 49.6% and -$5.04. Its own best w is 0.13. The plan fixed 0.2, so 0.2 it stays.

What it changed for 12/30: Petrobras 17 call from 44% and -$7.42 to 47% and -$6.19. All 9 two-week options and all 4 one-day options stay SKIP. One-day averages get $1 or so worse, because a few hours now weigh more. CoreWeave stays at about 69% to reach 4.00.

Good to know
- desk/ideas.csv up to and including 12/30 holds the numbers of the old clock, as the plan says.
- Since 2026-12-31 tools/what_if.py and the dashboard's what-if table use the same clock. The two agree to nine decimals on five dates. The SPY gamma map keeps calendar days, because Robinhood's volatility is quoted that way.
- No report day could be left out of the 40 pairs, because report dates of 2023 and 2024 are not on file. The expiry months were chosen to avoid most reports.
