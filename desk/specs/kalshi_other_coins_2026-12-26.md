# Fresh-data check of the one Bitcoin rule that came close (written 2026-12-26, before any result)

None of the 56 rules in desk/specs/kalshi_btc15m_2026-12-25.md passed. The closest was one of the 18 favorite and longshot rules: at the end of minute 5, buy the side whose ask is 0.90 up to 0.95. It made +1.62 then +2.17 cents a contract, t 1.1 each time, on 375 buys. One out of 56 looking that good is what luck gives. This tests that one rule, unchanged, on markets it was not picked from.

## Data
- Settled 15-minute markets on ETH, SOL, XRP, DOGE and BNB (Kalshi series KXETH15M, KXSOL15M, KXXRP15M, KXDOGE15M, KXBNB15M), from when the public list still has candles in bulk (about 2026-11-11) to 2026-12-25, with the best bid and ask at the end of every minute. Only the last two settled markets of each coin have been looked at, for volume and rules.
- Same contract as Bitcoin: the average of the last 60 seconds against the average of the 60 seconds before the window opened.

## Rule and costs
- End of minute 5, buy the side whose ask is at least 0.90 and under 0.95, at the ask, hold to the end. Fee 0.07 x P x (1-P). If a coin has no quote then, no trade.
- Harder version: pay 1 cent more.

## Pass (one rule, one test)
- All coins pooled: average above zero after fees with t at least 2.0. Coins move together, so t is the lowest of three: per trade, per 15-minute window (all coins in a window count once) and per day.
- Above zero before 12/05 and from 12/05, and in the harder version.
- The neighbors (0.80 to 0.90 and 0.95 to 0.99 at minute 5, and the same three bands at minutes 10 and 13) are shown for context. They cannot pass anything.

## What the answer changes
- Fails: the lead is closed and no more time goes into favorites.
- Passes: a second agent repeats it blind, then at least two weeks on paper at live prices. Real money is a separate decision by the user.
