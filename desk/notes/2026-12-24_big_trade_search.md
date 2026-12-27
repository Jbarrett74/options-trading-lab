# The one big trade, search on Thu 2026-12-24 (10:20 to 10:35am ET)

The user asked for one single call or put, bigger than the $60 and $200 limits. This is how the pick was made and what it is worth.

## Search
- 263 stocks and funds from two live scans where the last 20 and 60 days moved more than the options price in. 142 were big enough and had no report before the last sale day. 5,846 calls and puts at five expiries, at each name's live implied volatility.
- First test (each stock's own past, eight views, quiet holiday week counted): 32 options above $0 in all eight views. Best were CHWY puts, EQT puts and CRWV calls.
- Second test (single days shuffled, so a few lucky stretches cannot carry a result, future moves guessed from the history of 139 stocks and funds): 88 of 4,625 above $0 at a +50% sale. The two lists hardly agree, so most of the first list is luck.
- Real quotes removed most of the rest. CHWY has no Feb 19 strikes at 27.5 or 28, EPD's put is 0.65/1.58, EQT 50 put is 2.95/3.05 (not 2.80), AVGO's Feb options are far dearer than its 30-day figure suggests.

## What is left: CoreWeave (CRWV) 70 call, Feb 19 2027
- 2.91/2.97 at 10:29am ET, stock 56.89, open interest 24,545. Implied volatility 77%, against 98% over the last 20 days and 109% over 60 days (report day and biggest day left out).
- Own past: +50% reached 76 to 87% of the time. That rests on 6 separate stretches between reports (85, 96, 82, 100, 67, 41%), so it proves little.
- Shuffled days, with the option marked by trading days: at 95% future moves +50% is reached 65% of the time, average -$4 a contract. A double 51%, average +$9. At 82%, which is what the option prices in for a normal session, 60% and 44%, average about -$26. A miss loses about $290 of $297.
- Break-even for a +50% sale is about 66%.
- Every other CRWV expiry and strike in reach came out worse.

## Bought
The user said "ececute coreweave forget about the limits" before the two outside checks were back. 1 contract filled at 2.97 at 10:36am ET, stock 57.10 at 10:35am. Above $3.00 this option trades in 5-cent steps, so the sell choices are 4.45 (about +50%) or 5.95 (double). For 4.45 the stock has to reach about $61 in the next few days, $65 by Jan 15 or $69 by Feb 1.

## News check (agent, web, 10:35am ET)
- Good: +6.6% on Dec 23 after Altimeter bought back in (https://thecryptobasic.com/2026/12/24/coreweave-stock-jumps-over-6-after-altimeter-discloses-renewed-investment/). The company says funding for its backlog is covered through 2027 (https://www.coreweave.com/news/coreweave-advances-financing-strategy-to-fund-existing-backlog-through-2027).
- Bad: nearly $11B of debt falls due in 2027, and the investor Steve Eisman thinks bankruptcy is possible (https://finance.yahoo.com/markets/stocks/articles/big-short-investor-steve-eisman-142414375.html).
- Report date not confirmed. Robinhood and Yahoo say Feb 25, TipRanks Mar 4, Earnings Whispers Feb 9 (https://www.earningswhispers.com/stocks/CRWV). Feb 9 would fall before the last sell day.
- Second check (agent, web, 10:37am ET): closing prices match three other sites. The company has set no report date. Feb 9 looks like a formula (last report plus 13 weeks) and Feb 25 is a projection too. No split, merger or contract change found, but the options clearinghouse memos could not be opened. Shares sold short: 26% (Finviz) to 31% (Yahoo) of the float on Nov 30.
- Feb 5: a 60-day limit on share sales by the company and insiders ends (https://www.sec.gov/Archives/edgar/data/1769628/000162828026077548/coreweave-finalprosupp.htm).

## Odds recheck (separate agent, its main script rerun and matched, 10:43am ET)
- Tested on 29 other stocks that had moved like CoreWeave, 43 separate stretches. A +50% sale was reached about 60% of the time (90% range 52 to 70%), average about -$30 a contract, and it needs 67%. A double about 46% (38 to 58%), average about -$20, and it needs 50%.
- CoreWeave's own 76 to 87% came from the order of the days in six stretches. Shuffling the days inside them cuts it to 60%.
- To break even the stock has to keep moving at 104 to 112% for the +50% sale, or 89 to 99% for the double. Similar stocks did that 16 to 24% and 32 to 50% of the time. Their middle was 89%, under the 95% used above.
- A 5-point drop in implied volatility costs about $39 at once.
- So the option is not shown to be cheap. Both sell prices lose a little on average, and the gap between them is too small to trust.
- The 98% and 109% above leave out the biggest day. With it they are 106% and 115%.

## Sell order
4.45 GTC, placed 10:59am ET after the user's "Sell CoreWeave at 4.45" (order 6b2d4152). The option was 2.95/3.05. From about that price the test filled 4.45 about 64% of the time and 5.95 about 49%, and both averaged about the same as selling right then.

## Second check on the sell price (separate agent that did not see the other work, rerun and matched, 11:01am ET)
Every figure is against selling right then at 2.82.
- If the stock moves only as much as the option prices in (5.0% a day), 4.45 averages +$3 and fills 59% of the time, 5.95 averages +$3 and fills 44%, and no order averages $0.
- If it keeps moving the way it has since it listed (6.6% a day), they average +$48 (68%), +$82 (55%) and +$221.
- With no order the option ends near zero 69% of the time and beats selling right then only 18 to 22% of the time. Over half of its average comes from the best 5% of outcomes. If moves run 20% under what the option prices in, it averages -$103.
- The checker would use no order. Claude kept 4.45, because a single trade gets the typical result and not the average, and the better average rests on a forecast nobody can check.

## Why Feb 19 (the user asked on 12/25, test replayed with the 10:24am ET quotes of 12/24)
- Four calls that each cost about $300, single days shuffled, future moves at 95%. Reached +50%: Jan 15 60 call (3.00) 52%, Jan 22 61 call (3.30) 55%, Jan 29 64 call (3.05) 56%, Feb 19 70 call (2.92) 61%. Average -$53, -$50, -$44 and -$23 a contract. The order is the same at 77, 85 and 106%. All four lose on average. A separate agent wrote its own version that counts daily closes only: 46%, 49%, 50% and 55%, with Feb 19 best at every size of move.
- The search only took dates whose last sell day comes before the expected report. For Feb 19 that is 2/16 against 2/25, and 2/25 is not confirmed.
- Not tested: Feb 5, and anything after Feb 19. The next one listed is Mar 19, which would run through the report.

## Missed on 12/24, found on 12/27: CoreWeave left the Nasdaq-100
- It was dropped before the open on Mon 12/21, with four other stocks, by the yearly size ranking (https://www.nasdaq.com/press-release/nasdaq-announces-annual-reconstitution-nasdaq-100-indexr-2026-12-12). Neither search on 12/24 mentioned it.
- Funds that copy the index had to sell by then, three days before the call was bought, so that selling should be over. [Likely] The stock closed at 57.05 on 12/24. No change to the advice: leave the 4.45 order, add no money.
- No other company news dated 12/26 or 12/27 was found in one search.
