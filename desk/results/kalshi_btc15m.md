# Kalshi 15-minute Bitcoin markets: do the simple bot rules make money? (2026-12-25)

Decision this was for: is a bot on Kalshi or Polymarket worth real money?

Answer: no. None of 56 simple rules made money after fees on 5,138 real markets. [Likely, one 55-day stretch] A second agent rebuilt 48 of them blind from the raw files, and none passed there either. The one rule that came close was then tested on five other coins and made nothing.

Spec: desk/specs/kalshi_btc15m_2026-12-25.md, committed in 681af47 before any result. Code: desk/lab/strategies/kalshi_btc15m/ (dl.py and cb.py fetch the data again, about 15 minutes). All 56 rows: desk/results/kalshi_btc15m_registry.csv.

## The data
- 5,138 settled markets, 2026-11-01 to 12-25, with Kalshi's real best bid and ask at the end of every minute. All 5,138 results match the start and end prices.
- Design 11/01 to 12/04 (3,149 markets), holdout 12/05 to 12/25 (1,989).
- The gap between bid and ask is usually 1 cent. The taker fee is 0.07 x P x (1-P), 1.75 cents at 50 cents.

## Results, average cents per $1 contract after costs
| Family | Design | Holdout |
|---|---|---|
| Follow or fade the last windows, hour, four hours (12 rules) | -4.60 to +0.35 | -4.24 to -0.03 |
| Buy the side ahead or behind at minute 2 to 12 (12) | -2.94 to -0.45 | -3.96 to +0.09 |
| Buy cheap longshots or heavy favorites (18) | -3.93 to +3.38 | -3.92 to +2.17 |
| Side ahead with a target and a stop (4) | -3.31 to -2.97 | -2.60 to -1.61 |
| Rest orders on both sides (3) | -11.12 to -5.91, about -2 after a fix below | -9.83 to -5.70, about -2 after the fix |
| Fair value from the live Bitcoin price (6) | +0.04 to +1.80 | -0.93 to -0.07 |
| Random side, the yardstick (expected about -2.1) | -1.03 | -1.91 |

- **Prices are about right.** Something that costs 45 cents won about 45% of the time. What is left is the fee and the gap.
- **The closest thing to an edge:** buy the side that costs 90 to 95 cents with ten minutes left. It won 94% of 375 tries at an average cost of 91.8 cents, +1.62 then +2.17 cents. t is only 1.1 each time, and one good-looking rule out of 56 is what luck gives. One loss wipes out about 12 wins.
- **Correction to my first run:** it booked resting orders that would have filled at once at the order price instead of the better market price, so it made that family look worse than it is. With that fixed it still loses about 2 cents a contract on each side that fills.
- The test can see an edge when there is one. Fed Bitcoin prices one minute early, the fair-value rule makes 10.8 cents a contract. [second agent]

## What betting for fun costs
$5 a bet on a random side at the end of minute 1, drawn from the real windows. Average cost about 22 cents a bet.

| Bets | Average result | Ahead at the end |
|---|---|---|
| 20 | -$5 | 42% |
| 100 | -$23 | 33% |
| 500 | -$112 | 17% |
| 2,000 | -$446 | 3% |

After 100 bets the bad case (1 in 20) is about -$109 and the good case about +$66.

## What this test cannot see
- Moves inside a minute, above all the last seconds, when the 60-second average is nearly known. That is a race against firms with faster data.
- Order sizes, and how far back in line a small resting order stands.
- Bitcoin fell from about 78,000 to 49,000 in this stretch. Other markets may differ.

## What is on GitHub
An agent read about 60 public projects on 12/25. Nothing was downloaded or run. The first three numbers below were checked again at the source.
- No project shows that its own code makes money on 15-minute Bitcoin. [Likely]
- https://github.com/adikaushalll/kalshi-15m-crypto-research made 13% (DOGE) and 18% (HYPE) a trade in its backtest, then lost 7.3% a trade over 3,755 live paper trades in 9 days. Its Bitcoin bots lost on paper too.
- https://github.com/mlysophia/kxbtc15m-overbet-study bought the strong favorite of the first five minutes and made 2.1% a trade on 1,393 trades, December 2025 to August 2026. That is close to the best rule above. It was the best of ten windows tried, and 2 cents of slippage takes nearly all of it.
- https://github.com/Charlesganu2004/kalshi-15m-backtester replayed a YouTube bot's rule on 273 trades and lost 2.5 cents a contract.
- The only published log of a Kalshi 15-minute bot with real money lost $10 over 91 trades on Bitcoin and other coins (https://github.com/5ynwbg9yry-bit/kalshi-15m). Its account was down to 3 cents after $142 of deposits, and the agent could not match all of its numbers.
- One Polymarket wallet made about $423,000 on this market by holding both sides, October 2025 to February 2026 (the agent's count from public data). It stopped on 2/20 and its code is not public.
- **Copies of these bots have been caught stealing wallet keys**, some with this exact market in the name. Reports: https://panther.com/blog/mapping-the-contagious-trader-delivery-network and https://kmsec.uk/blog/contagious-trader/. Never download one.

## The same bet on two exchanges
Kalshi and Polymarket US run the same bet. The index is the same, and so was the start price in all 6 windows recorded. Buying Yes on one and No on the other for under $1 would lock in money. Plan: desk/specs/two_exchange_gap_2026-12-25.md. Recorded 11:42pm to 12:57am ET on Christmas night.
- 133 fair same-second comparisons. 10 had a gap before fees (8%), and 1 was left after API fees (under 1%). The plan said to drop the idea below 5%. **Dropped.**
- The one that was left paid 1.7 cents a contract, about $1.76 with $100 a side. Kalshi's price had jumped 4 cents within that second, so it may only be two prices read a moment apart. [Likely]
- Polymarket's free prices refresh about every 30 seconds, so a gap between refreshes could not be seen. My first recording ignored that and showed fake gaps of up to 9 cents.
- One hour on a holiday night is a small sample.

## The closest rule on five other coins
Buying the 90 to 95 cent side after five minutes was tested once more, unchanged, on ETH, SOL, XRP, DOGE and BNB, where it was not picked from. Plan: desk/specs/kalshi_other_coins_2026-12-26.md, committed in 75fdd87 before the download. Code: other_coins.py, which gives the known answer when it is fed the Bitcoin data.

| | Buys | Won | Average after the fee |
|---|---|---|---|
| All five coins | 2,047 | 92.3% | -0.06 cents, t -0.1 |
| Before 12/05 | 1,362 | 91.8% | -0.56 cents |
| From 12/05 | 685 | 93.4% | +0.95 cents, t 0.7 |
| Paying 1 cent more | 2,047 | 92.3% | -1.00 cent |

**Fail.** The rule costs what it wins, so the Bitcoin result was luck. [Likely] The lead is closed.
