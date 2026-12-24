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
