# Short-term trades for Wednesday morning, 12/23/2026

Asked at 1:43am ET: look for new short-term money for the morning, and "i want to risk my whole account on this now actaully". Answer: pass, and do not put the whole account on one trade. Limits were not changed.

## What was found
- No liquid stock or ETF with a scheduled catalyst this morning that is worth trading. [Likely] The market-wide items are PCE, Q3 GDP, durable goods and jobless claims at 8:30am ET and new home sales at 10am.
- Nvidia has an open item with no date: Congress passed a chip-export bill and the president may sign or veto it. NVDA 12/24 135 call 1.89/1.93 at Tuesday's close, so one contract is over the $60 limit.
- The overnight drop reversed. SPY was about 726.7 at 1:49am and 729.3 to 729.4 at 4:51am, against Tuesday's 728.70.
- The one older idea that held up on 2023 to 2026 engine prices (IWM call spread after a day of -1% or worse, desk/results/originals.md) is not on. IWM fell 0.75% on Tuesday. It also failed on real option prices.

## Odds of buying one SPY call or put at 10am, sold at +50% or at 3:45pm
Two models, built separately, both matched to SPY's real quotes at Tuesday's close. Days with VIX 15 to 20.
Mine: 1,071 days, 2015 to 2026-12-11, desk/lab/strategies/morning_odds/morning_odds.py. Checker: 892 days, 2015 to 2025, half days and quarterly expirations left out, and rebuilt a second time from the raw minute file with the same result.

| | Mine | Checker |
|---|---|---|
| Reached +50%, calls and puts | 43 to 64% of days | 49 to 64% |
| Average result, calls and puts, today or Thursday expiry | -2% to -18% of the price | 0% to -18% |
| Bought with the morning's move | +1% to -25% | -3% to -18% |
| Bought against the morning's move | +3% to -13% | +1% to -14% |
| Whole stake on one trade, stake down more than about 40% | 12 to 45% of the time | 29 to 43% |
| Whole stake five times in a row, down more than about 40% | 40 to 94% | 50 to 93% |

- The ranges cover at the money and 0.5% out of the money, and two volatility levels (the quoted one, and one set so the option was fairly priced on these days). The checker's stake rows use the quoted level only.
- Buying against the move is the only version with any sign of life, and it is weak. At the quoted price it averaged +1% to +4% on 528 days since 2023 (error about 3 points), about 0% in 2015 to 2019 and -12% to -24% in 2020 to 2022. The best row (Thursday expiry, at the money) is at -6% on 162 days in 2026. At the dearer price it is -6% to +1% since 2023. The checker, whose days stop at 2025, saw +3% to +10% since 2023 and -4% to -13% before. Seen after the fact, so it is a hint and not a result.
- With a fair price and no edge, the same trade loses 2% to 5% from the bid/ask alone (checker's synthetic days). The history looks like that, plus a little worse.

## What this does not show
- Prices are modeled. Real same-day option bars on file cannot check them (11 contracts, 10 of them with frozen prices). Against three real December mornings the checker's model was within 8% at the money and 31% further out.
- Release mornings like this one were not tested separately, and neither were QQQ or IWM.
- Going all in would also break the $60, $200 and one-at-a-time rules, which are the user's own numbers or picks.
- Robinhood's current day-trade rule for this account: not confirmed. FINRA dropped the $25,000 minimum from 6/4/2026, and brokers have until 10/20/2027 to follow (https://www.finra.org/rules-guidance/notices/26-10). No same-day round trips in the orders since 12/1.
