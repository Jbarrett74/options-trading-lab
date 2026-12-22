# Cross-asset daily prices, design window only

cross_asset_daily_2010_2017.csv.gz: date, symbol, open, close for 12 funds (EEM, EWG, EWH, EWJ, EWU, FXI, HYG, TLT, USO, UUP, VGK, XLU), 2010-01-04 to 2017-12-29, 2,012 sessions each, none missing against the SPY calendar.

Source: Robinhood get_equity_historicals, daily, regular hours, adjustment_type "split", pulled 2026-12-22. Prices exclude dividends, so a fund drops by its payout on each ex-date (HYG and TLT monthly, XLU quarterly).

Two repairs and one warning:
- The vendor's split-adjusted series still contains the 2016-11-07 reverse splits of EWJ (1 for 4) and EWU (1 for 2). Earlier prices are multiplied by 4 and 2 here. After that the largest one-day move in any fund is 12%.
- adjustment_type "all" is not usable for returns. It subtracts dividends as a fixed dollar amount, which pushes old prices far too low (XLU by more than half), and it has bad prices on 2009-07-22. It was pulled first and thrown away.
- Only the design window is here on purpose. 2018 and later is pulled only for an idea that passes the design stage.
