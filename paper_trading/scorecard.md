# Real-money scorecard (account ending 8530)

Source: Robinhood realized P&L and trade history, pulled 2026-12-18. Every fill rechecked against Robinhood's order list on 2026-12-22. Open positions and orders checked 2026-12-28 12:56am ET, prices are the closing quotes of Thu 12/24. Robinhood is the authority. Every run that touches a real position updates this file.

## All time

| Closed | Trade | Bought | Sold | Result |
|---|---|---|---|---|
| 11/11 | KKR 105 call exp 11/20 | 0.65 on 11/9 | 1.30 | +$65 |
| 11/12 | RGTI 10.5 put exp 11/20 | 0.23 on 11/11 | 0.58 | +$35 |
| 11/12 | NU 12.5 call x2 exp 11/20 | 0.34 on 11/5 | 0.27 (sold by the agent without asking) | -$14 |
| 11/16 | SPY 760/759 put spread | 0.37 on 11/12 | 0.81 | +$44 |
| 12/3 | SPY 755 call exp 12/4 | 0.31 on 12/1 | 0.03 | -$28 |
| 12/8 | NVDA 170/172 call spread exp 12/18 | 0.80 on 11/12 | 0.04 | -$76 |
| 12/24 | IWM 278 call exp 1/15 (small trade 1 of 20) | 0.59 on 12/22 | 0.76 | +$17 |
| open | IWM 253/251 put spread exp 1/15 | 0.55 on 12/15 | worth 0.105 mid, 0.08 to sell, sell order 1.10 working | about -$45 to -$47 |
| open | CRWV 70 call exp 2/19 (one big trade, not one of the 20 small ones) | 2.97 on 12/24 | worth 3.015 mid, 2.93 to sell, sell order 4.45 working | about +$5 to -$4 |

- Realized: +$43 before fees (+$26 through 12/8 from Robinhood, plus $17 on 12/24). The repo ledger says +$42.72. The gap is fees taken off some rows. The exact fees charged in November: not found.
- Including both open trades: about +$3 to -$8 all time at those quotes, about -$107 at the stock prices of 12/28 12:56am ET.
- First four closed trades (11/11 to 11/16): +$130. Everything since (12/1 on, both open trades included): about -$127 to -$138.
- Account value and cash are kept off this public page.

## What happened after each exit (from Robinhood daily closes)

- KKR: fell to 88.54 by 11/20. Selling at 1.30 was right, the call would have expired worthless.
- RGTI: fell to 7.16 by 11/20. The put would have been worth about 3.34 at expiry ($334). Selling at 0.58 left about $276.
- NU: jumped to 13.22 on 11/13, the day after the unapproved sale. The calls closed at 0.80, so the pair was worth $160 against $68 paid (+$92). Selling at 0.27 got -$14, so the sale cost about $106 against that close. Held to 11/20 they went to 0.01.
- NVDA: closed 166.19 on the day the spread was bought and fell to about 130. Held four weeks into a near-total loss.
- IWM put spread (still open): IWM was 258.72 at entry, 266.81 at the 12/18 close, 265.74 at 2:32pm ET 12/22 and 265.10 at 10:16am ET 12/23. It makes money at expiry only with IWM under 252.45. The bearish view has been wrong so far.

## What this does and does not show

- Nine trades, two of them still open. That is far too few to tell skill from luck in either direction.
- The winners were held 1 to 4 days and sold into a sharp move. The losers were held while the move went the other way.
- Exits moved the result more than entries: KKR's early sale was right, RGTI's early sale and the NU sale cost money.
- No tested strategy has an edge yet (557 variants, desk/registry.csv and desk/results).

## Proposals not taken

| Date | Proposal | Outcome |
|---|---|---|
| 12/16 | SPY 690/689 put spread exp 12/18, 0.50 (paper test only) | -$50.04, expired worthless 12/18 (SPY 727.32 at the last 5-minute bar) |
| 12/18 | SPY 740/742 call spread exp 12/31, 0.50 | withdrawn by Claude, no edge, not placed |
| 12/18 | SPY 739/740 call spread exp 12/31, 0.28 (first small real trade) | skipped by the user 12/21 on Claude's advice, not placed |
| 12/19 | SPY 734/735 call spread exp 1/8, 0.49 (alternative to the 739/740, $30 cap lifted to $60) | never approved, not placed. Spreads are off for now (12/22) |
