# What a weekend costs an option buyer (2026-12-28)

**Answer: a little more than one weeknight, and far less than three days' worth. On large stocks about 2% of the option's price, $1 on a $50 option. On index funds nothing clear. The plan's bar was not met, so nothing changes in when the desk buys or sells.** [Certain about the numbers, Likely about the future]

Plan: desk/specs/weekend_2026-12-28.md, committed in 867f4a0 (amended in d5e8d86) before any result. Code: desk/lab/strategies/weekend/. A second agent rebuilt it from the plan alone and got the same first line and the same verdicts. Its large stocks lose 1.9 points instead of 2.1, and its N2 is +2.2 on 98 dates, because it filters less.

Real closes of 485 expired SPY, QQQ and IWM options at 0.10 to 2.00 with 3 to 35 days left, 6,914 daily steps, December 2017 to November 2026, and of 240 call and put pairs on 30 large stocks in 2025 and 2026. Percent of the option's price from one close to the next, the stock's own move taken out, each date counted once.

| | Weekend | Weeknight | Difference | t |
|---|---|---|---|---|
| N1 every weekend, index funds | -3.2% | -1.1% | -2.1 | -0.8 |
| 2018 to 2021 | +1.4% | -2.9% | +4.2 | 0.9 |
| 2022 to 2026 | -6.9% | +0.3% | -7.2 | -2.7 |
| Large stocks | -1.4% | +0.7% | -2.1 | -4.9 |
| N2 the last weekend, 7 days left to 4, index funds | +1.9% | -3.0% | +4.9 | 0.6 |
| Large stocks | -2.9% | +0.2% | -3.2 | -3.0 |

- The bar was 2 points (N1) and 4 points (N2) with t 3.0 on the index funds and the same sign everywhere. Neither gets there. Large stocks do lose about 2 points more over a weekend, which is small next to the bid/ask gap, about 5% on both options pitched on 12/28 (0.21/0.22 and 0.40/0.42).
- If a weekend cost three days of time value, the difference would be about 21 points on these cheap options. Made-up fair prices on the same days show that.
- A few wild dates move the average. Cut at plus and minus 100% it is -3.4 points, t -2.0.
- Not known: whether an option's last price and its fund's last price were taken in the same minute.

## The odds tool counts weekends wrong, and it matters little
tools/idea_odds.py counts calendar days, so it takes too much off an option over a weekend and too little on a weeknight. Real minus priced, weekend against weeknight: 19.8 points, t 10.5, the same sign in both halves.

A fix was planned first (desk/specs/odds_clock_2026-12-28.md, 1d0f363): count market days, and let a day without a session count w of one. **It missed its own bar, so the tool is unchanged.**

| | Gap with calendar days | Its own w | Gap with w 0.1 | Gone |
|---|---|---|---|---|
| Index funds 2018 to 2021 | +20.4 | 0.01 | +2.5 | 88% |
| Index funds 2022 to 2026 | +19.3 | 0.14 | -1.1 | 94% |
| Large stocks 2025 and 2026 | +3.6 | 0.26 | -1.0 | 71%, needed 75% |

What it would change: this morning's 17 options were judged again on both clocks (clock_today.py). All 17 stay SKIP, and the averages of the best four move by 19 to 44 cents. Next version: w 0.2, checked on stock options of 2023 and 2024 that nobody has looked at. Done on 12/30, it held: desk/results/odds_clock.md.
