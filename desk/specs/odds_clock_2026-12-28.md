# The odds tool should count market days (plan, 2026-12-28)

Written before any number of this fix. Known already: desk/results/weekend.md. At real prices an option loses about as much from Friday to Monday as over one weeknight. tools/idea_odds.py counts calendar days, so it charges three days for a weekend and too little for a weeknight (gap 19.8% of the option's price, t 10.5, same sign in 2018 to 2021 and 2022 to 2026, matched by a second agent).

**Decision it can change:** the chance and the average that the daily idea is judged by, so TAKE or SKIP. A check of a tool, not a strategy, so it is not in the registry.

## The new clock
- Between two closes, each market day counts 1 and each day without a session counts w. The rest of today keeps its share of 24 hours, because nothing on file says how an option loses value inside a day.
- A year is 252 + 113 w. The implied volatility is fitted on this clock too, so it can be compared with the stock's own swings, which count 252 days a year.

## Choosing w
The w that makes the gap (real minus priced, weekend against weeknight) zero is worked out three times: on the index fund options of 2018 to 2021, on those of 2022 to 2026, and on the 240 pairs of large stocks of 2025 and 2026. The middle one of the three is used, rounded to 0.1.

## It goes into the tool only if
1. With that w, the gap shrinks by at least three quarters in each of the three groups, against calendar days.
2. On the 234 real options of idea_odds_check/check.py, the tool's pricing on the path the fund really took is not more than $2 per $55 further from the real average than now, for calls and for puts. More than that points to a mistake in the code.
3. On made-up stocks with fairly priced options (idea_odds_check/false_take.py, fair on the new clock), the tool still never says TAKE where it never said it before.
4. A second agent, working from this plan alone, gets the same w and the same new odds for today's idea.

If a point fails, the tool stays as it is and the result page says so. If it goes in, tools/check_in.py --odds changes with it, because it uses the same functions. Ideas already logged keep the numbers the user was told.
