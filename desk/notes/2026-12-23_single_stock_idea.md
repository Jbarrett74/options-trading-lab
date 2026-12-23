# A single-stock option idea, 2026-12-23

The user, 11:30am ET: "start giving me trades every single fucking day", and objected to only IWM, SPY and QQQ. Answer for today: pass. Nothing was ordered.

## What was looked at
Eight liquid names where $60 buys an option close to the price: NU, F, PFE, AAL, CMCSA, RIVN, EEM, XLF. One call or put, expiry 1/8 to 1/22, bid/ask gap 10% or less, open interest 500 or more. No gamma map exists for any of them.

## Best found: NU 13.5 call, exp 1/15/2027
- 11:44am ET: 0.35 bid, 0.38 ask, NU 13.26, open interest 717, implied volatility 35%, realized 50% over 20 sessions. Cost $38.04. A sale at 0.57 makes about $19. Last sale date would be 1/12.
- Losing trades averaged about -$35, so it needs about 65% hits to break even.
- Two separately written programs, buying at the ask, selling at the bid, implied volatility held still:

| Past 12-session windows | Sale fills at daily highs | Closing prices only |
|---|---|---|
| Since 12/2021, about 1,250 | 69%, +$2 | 57%, -$3.35 to -$3.54 |
| Same, trend removed | 66 to 68%, +$0.64 to +$1.75 | 56%, about -$4 |
| Since 12/2023, 742 | 63%, -$0.81 to -$0.83 | 55%, -$4.30 |
| Same, trend removed | 60 to 61%, -$2.70 to -$1.81 | 52%, -$5.90 to -$7.06 |

- The windows overlap: about 104 and 62 separate ones. All of it is within noise of zero.
- After a run-up like this one (over 10% in a month, above the 20 and 50-day averages), since 12/2023: 53%, -$6.49. One program only, 176 overlapping windows.
- Runner-up: PFE 26 put, exp 1/15, 0.37: 64%, -$0.11 since 12/2021 and 56.5%, -$3.87 since 12/2023.
- Rules at the time: NU was not an allowed ticker (risk gate FAIL), and the one small-trade slot was held by the IWM 278 call. The user changed both at 1:14pm ET. The verdict is still skip.

## What $60 buys on Alphabet (11:43am ET, GOOGL 288)
Exp 1/15: the 290 call is 8.30/8.50, so $850. The 320 is 0.87/0.95, $95. The 330 is 0.42/0.46, $46, and needs GOOGL up about 14.6% by expiry to break even.

## Would a bigger limit help? [Likely, modeled]
No. The sell-rule test at real prices (desk/results/exit_rule.md) averaged -$2 a trade with 61% wins. With those odds, 20,000 simulated accounts of 20 trades each: the typical account ended about 15% lower at $60 a trade and 28% lower at about four times that. It fell below half of its start at some point in 49% and 83% of runs. The ticker list, not the limit, was what kept out near-the-price options on cheaper stocks. The user opened the list the same day, 1:14pm ET. A wider list gives more choice. Nothing here shows it gives better odds.

## Later the same day
- NU again, with past earnings windows left out and past moves scaled to today: 60% and -$2.07 a trade in the worst of eight versions. Same verdict, skip.
- Three trial runs of the new daily routine with live prices, 3:22pm, 3:31pm and 3:40pm ET: 22 options on 11 stocks picked from live scans. All skip. Funds were in the last scan and none passed the first cut. The closest was the RIG 5 call, exp 1/15, at 0.13: 59% and -$0.96 a trade at worst. Next PFE 27 call at 0.29: 60%, about -$2.10. Not logged in desk/ideas.csv, because the idea of that day was NU.
