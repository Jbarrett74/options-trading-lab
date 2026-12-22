# Real-money scorecard (account ending 8530)

Source: Robinhood realized P&L and trade history, pulled 2026-12-18 3:11pm ET. Open positions and account value updated 2026-12-22 12:57pm ET. Robinhood is the authority. Every run that touches a real position updates this file.

## All time

| Closed | Trade | Bought | Sold | Result |
|---|---|---|---|---|
| 11/11 | KKR 105 call exp 11/20 | 0.65 on 11/9 | 1.30 | +$65 |
| 11/12 | RGTI 10.5 put exp 11/20 | 0.23 on 11/11 | 0.58 | +$35 |
| 11/12 | NU 12.5 call x2 exp 11/20 | 0.34 on 11/5 | 0.27 (sold by the agent without asking) | -$14 |
| 11/16 | SPY 760/759 put spread | 0.37 on 11/12 | 0.81 | +$44 |
| 12/3 | SPY 755 call exp 12/4 | 0.31 on 12/1 | 0.03 | -$28 |
| 12/8 | NVDA 170/172 call spread exp 12/18 | 0.80 on 11/12 | 0.04 | -$76 |
| open | IWM 253/251 put spread exp 1/15 | 0.55 on 12/15 | worth 0.205 mid, 0.18 to sell now, sell order 1.10 working | about -$35 to -$37 |
| open | IWM 278 call exp 1/15 (small trade 1 of 20) | 0.59 on 12/22 | worth 0.59 mid, 0.58 to sell now, sell order 0.89 working | about $0 to -$1 |

- Realized: +$26 (Robinhood). The repo ledger says +$25.76, the gap is rounding.
- Including the two open IWM trades: about -$9 to -$12 all time.
- First four closed trades (11/11 to 11/16): +$130. Everything since (12/1 on, open IWM trades included): about -$139 to -$142.
- Account value $342.16 (cash $261.16, options $81) at 12:55pm ET 12/22. It was $340.18 at 3:11pm ET 12/18.

## What happened after each exit (from Robinhood daily closes)

- KKR: fell to 88.54 by 11/20. Selling at 1.30 was right, the call would have expired worthless.
- RGTI: fell to 7.16 by 11/20. The put would have been worth about 3.34 at expiry ($334). Selling at 0.58 left about $300.
- NU: jumped to 13.22 on 11/13, the day after the unapproved sale. The calls closed at 0.80, so the pair was worth $160 against $68 paid (+$92). Selling at 0.27 got -$14, so the sale cost about $106 against that close. Held to 11/20 they went to 0.01.
- NVDA: closed 166.19 on the day the spread was bought and fell to about 130. Held four weeks into a near-total loss.
- IWM: 258.72 at entry, 266.85 on 12/18. The bearish view has been wrong so far. About 15% odds of finishing above breakeven by Robinhood's model.

## What this does and does not show

- Eight trades, two of them still open. That is far too few to tell skill from luck in either direction.
- The winners were held 1 to 4 days and sold into a sharp move. The losers were held while the move went the other way.
- Exits moved the result more than entries: KKR's early sale was right, RGTI's early sale and the NU sale cost money.
- No tested strategy has an edge yet (about 340 variants, desk/registry.csv).

## Proposals not taken

| Date | Proposal | Outcome |
|---|---|---|
| 12/16 | SPY 690/689 put spread exp 12/18, 0.50 (paper test only) | -$50.04, expired worthless 12/18 (SPY 727.32 at the last 5-minute bar) |
| 12/18 | SPY 740/742 call spread exp 12/31, 0.50 | withdrawn by Claude, no edge, not placed |
| 12/18 | SPY 739/740 call spread exp 12/31, 0.28 (first small real trade) | skipped by the user 12/21 on Claude's advice, not placed |
| 12/19 | SPY 734/735 call spread exp 1/8, 0.49 (alternative to the 739/740, $30 cap lifted to $60) | never approved, not placed. Spreads are off for now (12/22) |
