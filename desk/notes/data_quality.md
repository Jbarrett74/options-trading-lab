# Data quality notes

## Robinhood dividend-adjusted daily bars are wrong before about 2013 (found 2026-12-18)

get_equity_historicals with adjustment_type "all" and interval "day" for SPY, 2000-2026:
- The adjustment subtracts dividends in dollars instead of scaling prices, so old prices are far too low and percent moves are wildly off. Example: 2002-12-18 adjusted close 19.29 against a raw close of 89.80.
- There are also single-day spikes, for example 2003-01-03 adjusted 59.51 between 20.56 and 22.45.
- Days where the adjusted and raw daily returns differ by more than 1 point: 48 to 185 a year in 2000-2012, 8 to 21 a year in 2013-2016, 0 to 9 a year from 2017 on.

Use raw closes (desk/lab/data/*_daily.csv) and handle dividends explicitly, or pick windows that do not cross an ex-dividend date. The two raw pulls are kept in data/archive/robinhood/2026-12-18.jsonl.gz.

## Wrong prices in desk/lab/data/iwm_daily.csv (rechecked 2026-12-22)

Skip 2000-06-07 to 2000-06-13, 2005-02-17, 2005-02-24, 2005-03-30, 2005-03-31 and 2005-06-09 (a split that was never adjusted).

## The SPY 1-minute file runs in US/Eastern time (found 2026-12-22)

backtests/spy_1min/data/candles_1m.csv.gz is stored newest first until October 2025, then oldest first. Sort it by time before use, and do not convert it from UTC. The studies in docs/findings.md sections 7 to 12 read the wrong bars because of this. The corrected numbers are in the data warning in that file. The no-edge results did not change.

## The SPY 1-minute file has no August 2016 (found 2026-12-22)

backtests/spy_1min/data/candles_1m.csv.gz has no bars for August 2016 (23 sessions). July 2016 is stored twice instead, 15,318 exact copies. desk/lab/engine.py and the desk strategies drop the copies, so July is right and August 2016 is simply missing from every SPY intraday test. Daily closes are not affected.

## Robinhood's daily highs for cheap options are often wrong (found 2026-12-23)

Checked on 2,346 option days (IWM and SPY calls, 2018 to 2026). The high is more than 10% above fair value on 17% of days, sometimes 10 times too high. Closes are clean. Never count a high as a fill unless the ETF's own high that day supports the price at that day's implied vol. Do not add a cushion to the vol: 15% more vol makes a cheap option look worth 1.69 times as much. Working filter: rule "fixed" in desk/lab/strategies/exit_rule/real.py.

## SPY daily closes in 2005 to 2008 are about 4:15pm prices (found 2026-12-23)

desk/lab/data/spy_daily.csv against the last regular minute (3:59pm bar) of the 1-minute file: the typical gap is 0.06% to 0.14% in 2005 to 2008, 0.02% in 2009 and about 0.01% after that. SPY kept trading until 4:15pm in those years. [Likely the cause] engine.spot_at at 16:00 returns the daily close, so it has the same problem. Any test that compares the close with an intraday price must use the last regular minute instead. It turned idea Q7 of 12/23 from +$2.15 to -$1.08 a trade. Tests that start in 2010 or later are not affected.

## A missing day and broken volumes in the daily files (found 2026-12-24)

- 2011-01-03 is missing from spy_daily.csv, qqq_daily.csv and iwm_daily.csv.
- QQQ volume is broken on 2007-04-20, 2009-08-07, 2009-08-14 and 2012-07-09 (400 to 940,255 shares, against 40 to 113 million on the days before). IWM volume is broken from 2010-08-03 to 2010-08-23. Drop those rows before any volume test.
- The S&P 500 closes in the 12/19 pull lack 2007-02-07 and 2015-10-12.

## Put tests stop looking 45% below the price (found 2026-12-24)

The strike search in batch1223.py, batch1224.py and exit_rule/model.py ends there. On the worst days of October and November 2008 and March 2020 the model prices even that put at $58 to $359, and the code counts it as a $55 option. No verdict so far changes. Fix it before any put idea gets a validation look, because that period holds March 2020.

## Impossible values in the Cboe implied volatility files (found 2026-12-28)

desk/lab/strategies/cheap_options/implied.csv.gz, as Cboe publishes them: VXHYG is -19,738,470 on 2017-10-30, VXAZN 5.13 on 2017-03-13 after 16.16 the day before, and VXD 2.71 on 2021-07-13 between 14.86 and 15.51. The first one ruined a three-year average until it was dropped. Leave out values at or below zero, and those more than 1.6 times away from the middle of the five days around them. Test 5 of closest_kinds already refused prices from values at or below zero.

## Opening prices of expired options are too rough to use (found 2026-12-28)

7,304 daily steps on SPY, QQQ and IWM options, 2017 to 2026. From one close to the next the option follows delta times the fund's move with a correlation of 0.83. From the close to the next open it is 0.43. So a test that buys or sells at the open of an old daily bar measures bad quotes. Closes are fine.

## The first half hour is missing from the saved SPY option bars (found 2026-12-28)

In every file of desk/lab/data/intraday_options the bar that starts at 14:30Z (9:30am ET) holds one price: open, high, low and close are the same. The manifest called it an old price carried over until today, and that was wrong. Strike plus call minus put from those bars lands inside SPY's own range for that half hour in 21 of 22 pairs (15 cents allowed). Which moment it comes from is not known. It hides the move: on 12/28 the 738 call of 12/29 shows 2.05 for the half hour, while its 5-minute bars ran from 1.10 to 1.60 between 9:35 and 10:00am. Leave that bar out of any test. No test so far used these files. The 5-minute bars hold the half hour, but Robinhood keeps them for only about 7 to 9 sessions.

## Finding ex-dividend days (found 2026-12-28)

Robinhood's dividend-adjusted closes subtract dividends in dollars, so comparing daily returns flags most days. The gap in dollars between the plain and the adjusted close jumps on ex-dividend days: desk/lab/strategies/weekend/pull.py, dates in exdiv.csv. Four of SPY's 41 dates there are not dividends: our own closes on 2022-09-22 and 2024-02-13 differ from Robinhood's by 1.1% and 0.6% and come back the next day. Which side is wrong was not checked. The weekend test left those days out for nothing.

## The option model sells SPY calls too cheaply when near-term fear is high (found 2026-12-28)

The batch tests price every option from VIX, the 30-day measure, and the last 20 days. On 2,107 real closes of out-of-the-money SPY calls with 8 to 20 sessions left, the middle real price was 0.95 times the model's when VIX9D was lowest against VIX, and 1.54 times when it was highest. A call rule whose days come with near-term fear looks better in that engine than it is. Run desk/lab/strategies/fear_indexes/term.py on it before a design pass is believed. It has VIX9D from 2011 on.

## Real closes of cheap options can be wrong too (found 2026-12-29)

Daily closes were called clean on 12/23. Not always. The SPY 287 call of 2018-02-23 closes at 0.20 on 2018-02-02, 2.42 on 2018-02-05 while SPY falls 4%, and 0.52 a day later. One such price turned an average of -6.63 into +6.65 (desk/results/f5_real.md). After any test on real closes, look at the five best trades by hand and give the average without them.

A contract that Robinhood lists for a past date may not have traded yet on the day a test needs. Its bars then read 0.01 and interpolated. That took out 5 of 61 SPY trades. Try the next strike on the buy day before running, not only when the contract is missing.
