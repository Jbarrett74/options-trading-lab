# Three tests of the kinds that came closest, 2026-12-27, written before any result

The user, 2026-12-27: "What have been the ways you've been most commonly finding actual edges on this trade? And I want you to just start testing those more frequently."

No edge has been found so far (0 of 526 versions passed). These are the kinds that got furthest:
1. A call after a sharp drop. IWM call spreads passed design, validation and holdout on modeled prices (+16 to +23 a trade), then fell to +5 (t 0.4) on 32 real trades.
2. A call ahead of company reports. +9.61 per $55 on real prices (t 2.4), but most of it was the market rising in those weeks. Reporting season also beat ordinary days in batch1217 (J2, by 5.63, t 2.4).
3. The last half hour when dealers must hedge. Passed until 2022, failed 2023 to 2026. Retired, and it stays retired.

Running the same rule on the same days again only makes a lucky result more likely. So every test below uses prices or years that rule has not seen. 11 variants in all.

What had been seen when this was written: counts of drop days, which option contracts exist, that the data sources answer, and the earlier results named above. No outcome of any test below.

## Test 1. A cheap call after a sharp drop, at real option prices (family drop_call)

Decision: may the daily idea pitch a cheap call the morning after IWM or SPY falls 1% or more, and call it a tested rule?

The dip call was retired on 2026-12-14 after 32 real trades. This is one reopening, because the user asked for more tests of the closest kinds, with 250 real trades instead of 32 and single calls instead of spreads. The answer is final for IWM and SPY through 2026-12-11. After that only new days count.

Not a clean slate: IWM's moves after drops in 2018 to 2026 were already seen in December, and they were good. SPY's were not looked at. So SPY has to be above zero too. QQQ is left out because it was the worst of the three in the first test and has no calibrated strike picker. That favors the idea, so a fail is a clear fail.

- Drop day: the fund closes at least 1.0% below its previous close, 2018-02-01 to 2026-11-20. A drop day is skipped if the last used one of the same fund is 10 or fewer sessions back. That gives 139 IWM and 111 SPY days (81 and 61 of them 1.5% or worse).
- Contract: a call that expires on the last session of a week, 13 to 17 sessions after the drop day (closest to 15). Strike: priced like a $0.55 option on that fund today as a share of the fund's price (IWM 0.207%, SPY 0.075%), picked at the drop day's close with the picker of the sell-rule test. The list was fixed before any price was pulled (desk/lab/strategies/drop_call/days.csv).
- A trade counts only if the real close on the buy day is 0.4 to 2.5 times that target and at least $0.08. Others are dropped and counted.
- Sale: the desk rule. Resting sale at +50%, else sold at the close three sessions before expiry. Same code, fills and costs as the sell-rule test (trade() in desk/lab/strategies/exit_rule/real.py, rule "fixed"): 2.5% each way plus fees, hard costs 1.5 times that.

| | Drop | Bought at |
|---|---|---|
| D1 | 1.0% or more | the close of the next session (the 10:08am run can only buy the next day) |
| D2 | 1.0% or more | the close of the drop day |
| D3 | 1.5% or more | the close of the next session |
| D4 | 1.5% or more | the close of the drop day |

Pass, all of these for the same variant:
1. Average above zero in 2018 to 2021 and in 2022 to 2026, and on IWM and on SPY.
2. Average above zero at hard costs, at least 100 trades.
3. t of 3.0 or more, clustered by the calendar month of the buy, both funds together.
4. Better than ordinary days by t of 2.0 or more: against the 196 calls of the sell-rule test (same funds, same price, same sale, bought on a fixed day each month, average -2.06 by month), and by the direction part alone (result minus the result with the fund's own moves taken out, T50 minus own_T50).
A pass is then rebuilt by a second agent from this text, checked on QQQ, and still needs 20 paper trades.

Power: the margin of error should be about $3 a trade, so this can confirm or kill an edge of $9 or more. A true edge of $3 to $6 would stay open.

## Test 2. Does a stock rise ahead of its own report? (family report_runup)

Decision: reports start in mid January. Should the daily idea prefer stocks that are one to two weeks ahead of their report, and sell before it?

The test of 240 reports from 2025 and 2026 could not tell the stock's own rise (0.27%, t 0.7) from luck. Older reports can, there are thousands.

### Data
- Prices: public daily file of 505 S&P 500 members as of early 2018, 2013-02-08 to 2018-02-07.
- Report dates: SEC filings of form 8-K with item 2.02 (results), with the time they were accepted, from data.sec.gov. Company numbers from two public lists. Stocks that cannot be matched are left out and counted.
- A filing less than 15 sessions after the last one kept for the same stock is ignored.
- F is the filing's calendar date in US Eastern time. L is the last session before F. T0 is the first session that closes (4pm) after the filing was accepted.
- A stock is dropped if its volume on T0 is not at least 1.15 times normal in the median (normal is the median of the 20 sessions before). That would mean a wrong company or wrong dates.

### Measure
- Buy at the close 10 or 5 sessions before L, sell at the close of L. L is a full session earlier than needed for reports after the close. That is on purpose, because some companies file hours after they publish.
- v is the standard deviation of the stock's last 60 daily returns, up to the buy day.
- Quiet group: all other stocks with prices on both days and no T0 from 2 sessions before the buy day to 10 sessions after L. At least 20 are needed.
- Excess = (the stock's return minus the average return of the quiet group over the same sessions) divided by v. For puts the sign is turned around.
- Hurdle: 0.25. A three-week option at the stock's price costs about 1.55 v and gains about half of the stock's move, so 0.25 is worth about $4 to $5 on a $55 option.
- Each report counts once. t is clustered by the calendar week of L.

| | Which reports | Side | Sessions held |
|---|---|---|---|
| R1 | all | call | 10 |
| R2 | all | call | 5 |
| R3 | the stock's move on the T0 of its last report, minus the average stock's move that day, was at least +2 v | call | 10 |
| R4 | the same move was -2 v or worse | put | 10 |
| R5 | top 10% of all stocks by return over the 252 sessions to the buy day | call | 5 |
| R6 | at least 5 stocks of the same sector had their T0 in the 10 sessions up to the buy day, and their average move (as in R3) was +0.5 v or more, or -0.5 v or less | call after good ones, put after bad ones | 5 |

Reasons: R3 and R4, prices react too slowly to a surprise, so the next report leans the same way (Bernard and Thomas, 1990). R5, last year's winners draw attention and buying just before they report (Aboody, Lehavy and Trueman, 2010). R6, the first reports of a sector say something about the rest (Foster, 1981). All from memory, not looked up.

### Order and pass bar
1. Design, 2013 to 2018: average excess at least 0.25 and t at least 3.0. Without reports that look late (volume on L at least twice normal and a move of 2 v or more on L) the t must still be at least 2.0.
2. Only a rule that passes goes on to 170 busy stocks from 2022 to 2026 (without the 30 stocks of earnings_run in 2025 and 2026): average at least 0.25 and t at least 2.0.
3. Then real option prices, a rebuild by a second agent and 20 paper trades.

### Checks before results are read
- The same windows moved 30 sessions earlier must show no excess for R1 and R2 (t between -2 and 2).
- Average size of the move on T0, in v, must be at least twice that of an ordinary session.

## Test 3. Does the whole market rise in reporting season? (family report_season)

Decision: from January 8 to February 4, should the daily idea lean to calls over puts?

Both near misses ahead of reports point at the market and not at the stock. 2005 on has been used, so this looks at older years.

- Data: daily US stock market return above Treasury bills, Kenneth French's data library, July 1926 on.
- Season: a session whose previous session falls on calendar day 8 to 35 of a quarter (January 8 to February 4, April 8 to May 5, July 8 to August 4, October 8 to November 4). Same window as J2, one session at a time.
- Per quarter: average daily return in season minus the average of the other sessions of that quarter. One number per quarter, plain t.
- S1, the only variant: 1970 to 2004, 140 quarters. Quarterly reports have been required since 1970 (from memory).
- Pass: difference above zero in 1970 to 1987 and in 1988 to 2004, and t of 3.0 or more. With t from 2.0 to 3.0 it is a hint, good for paper trades only. Under 2.0 there is no calendar lean.
- 1926 to 1969 and 2005 to October 2026 are printed for information and cannot change the verdict.

## Considered and not run
- The last half hour with dealer gamma: retired, gone since 2021.
- Overnight gap fades on single stocks (one_day_jump): the big numbers came from leaving out the wildest day. Nothing left once fixed.
- Selling put spreads in an uptrend (regime): spreads are switched off by the user, and the loss is over $60.
- Dips in single stocks: already worse than average twice (stock_pick S4, one_day_jump).

## Amendment 1, 2026-12-27, written after the results of tests 1 to 3 and before test 4 was run

A fault in the sale code of test 1. For a sale at the opening bell, trade() in exit_rule/real.py prices the option with the average of the last and the same day's closing implied vol. When fear jumps after the open, that invents a sale. The best SPY trade (+462 on 2018-02-05, a day SPY fell 4%) came from it, and Robinhood's close of that option that day (2.42, then 0.52 a day later) is itself a blown-out quote. The verdict does not change: test 1 failed as written, and it also fails with sales at the target only and with closes only. Both are reported next to the planned version.

### Test 4. Does the market bounce after a sharp drop? (family drop_market, 2 variants)
Added because test 1 covers nine years. Stock moves only, on years no test here has used.
- Data: the market return of test 3 (return above bills plus bills).
- Drop day: the market falls 1.0% or more. A drop day is skipped if the last used one is 10 or fewer sessions back, as in test 1.
- Bounce: the market's return above bills over the sessions after the drop day, minus the same number of sessions at the average of the period tested. M1 is 5 sessions, M2 is 12 sessions.
- Judged on 1970 to 2004, t clustered by calendar quarter. Pass: above zero in 1970 to 1987 and in 1988 to 2004, t of 3.0 or more, and at least 0.25 of a normal daily move (60-session standard deviation up to the drop day). From t 2.0 to 3.0 it is a hint.
- 1926 to 1969, 2005 to 2017 and 2018 to October 2026 are printed for information.

## Amendment 2, 2026-12-27, written after tests 1 to 4 and before any number of test 5 existed

Tests 1, 3 and 4 failed and test 2 failed in the first run (its rebuild is still out). So the closest kinds have nothing left on past data. The next kind is the belief behind the daily idea, which was never tested by itself.

### Test 5. Are options that look cheap against the stock's own swings better buys? (family cheap_options, 5 variants)
Decision: tools/idea_candidates.py --rank only keeps names whose last 20 and last 60 sessions were at least as wild as the options imply. Keep that filter, change it, or drop it? Relatives: M8 (moves after calm streaks) beat ordinary days by more than any other idea (+13.33, t 3.1) and still lost money.

- Data: Cboe's daily 30-day implied volatility indexes, https://cdn.cboe.com/api/global/us_indices/daily_prices/ (file name, then _History.csv), closes, to 2026-12-24. Pairs: VIX SPY, VXN QQQ, RVX IWM, VXD DIA, VXAPL AAPL, VXAZN AMZN, VXGOG GOOGL, VXGS GS, VXIBM IBM, VXEEM EEM, VXEWZ EWZ, VXGDX GDX, VXSLV SLV, GVZ GLD, OVX USO, VXFXI FXI, VXTLT TLT, VXHYG HYG. Prices: Robinhood daily closes, split-adjusted, from 2010.
- Trade: at the close, buy the call and the put at the stock's price with 21 sessions left, half the money in each, and hold to the end. That is the average of a random call or put, so no direction is needed. Price: Black-Scholes at the index value, 30 calendar days, no rates. Result = 55 dollars times (absolute move over 21 sessions divided by the price of both, minus 1), less costs of 2.65% of the price (hard 4%).
- These indexes run a little above the at-the-money implied vol, so the level of the results is too low by a few percent of the price for every variant and for ordinary days alike. The comparison with ordinary days is the fair part.
- IV is the index close. H20, H60 and H252 are standard deviations of the last 20, 60 and 252 daily log returns, times the square root of 252. A signal uses closes up to the buy day only. "Own past" is the 756 sessions before the buy day (at least 504 needed).

| | Buy when |
|---|---|
| C1 | H20 and H60 are both at least IV (the filter in use) |
| C2 | IV over H60 is in the lowest 20% of its own past |
| C3 | IV over H252 is in the lowest 20% of its own past |
| C4 | the 3 of all names with the lowest IV over H60 that day (at least 10 names) |
| C5 | IV is in the lowest 10% of its own past |

- Every session counts as a buy day. t is clustered by calendar quarter. Ordinary days: all sessions of the same name in the same period, whether or not the signal is on. Extra = result minus that average.
- Periods of PREREG: design to 2017, validation 2018 to 2022, holdout from 2023. Design needs an average above zero at base and hard costs, t of 3.0 or more, and extra above zero with t of 2.0 or more. Validation and holdout are opened only for a variant that passes design, except for C1: it is in use today, so its extra is shown for all three periods whatever happens.
- For the filter in use: extra above zero in all three periods and t of 2.0 or more over all years, keep it. Extra below zero in at least two periods, drop it. Anything in between, keep it only as a way to save work and say it has not been shown to help.
- Checks before results are read: with IV replaced by the volatility that follows (a cheating rule, lowest 20% of IV over the next 21 sessions' volatility) the average must be far above zero. A random 20% of days must show an extra near zero.
- A pass still needs real option prices, a rebuild by a second agent and 20 paper trades.
