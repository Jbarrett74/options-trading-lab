# Data quality notes

## Robinhood dividend-adjusted daily bars are wrong before about 2013 (found 2026-12-18)

get_equity_historicals with adjustment_type "all" and interval "day" for SPY, 2000-2026:
- The adjustment subtracts dividends in dollars instead of scaling prices, so old prices are far too low and percent moves are wildly off. Example: 2002-12-18 adjusted close 19.29 against a raw close of 89.80.
- There are also single-day spikes, for example 2003-01-03 adjusted 59.51 between 20.56 and 22.45.
- Days where the adjusted and raw daily returns differ by more than 1 point: 48 to 185 a year in 2000-2012, 8 to 21 a year in 2013-2016, 0 to 9 a year from 2017 on.

Use raw closes (desk/lab/data/*_daily.csv) and handle dividends explicitly, or pick windows that do not cross an ex-dividend date. The two raw pulls are kept in data/archive/robinhood/2026-12-18.jsonl.gz.
