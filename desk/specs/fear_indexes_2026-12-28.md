# Cboe's other fear indexes (F1 to F5), written before any result

Committed alone, before any result of these signals was computed. Thresholds were set from dates only: how often each signal fires in the design window and how many of its days belong to rules that already failed. SHA-256 of desk/lab/strategies/fear_indexes/signals.py when this was written: 5b2a1ccc22b77006f6217d1f20a308a28d9cce12cf8b7c93ca5f5f7d11734d12.

Question: do VIX's lesser-known relatives say when one cheap SPY option is worth buying? None of them is in the registries (searched 2026-12-28).

## Trade, periods, bar
The same as desk/specs/batch_2026-12-24.md, unchanged, with its code (desk/lab/strategies/batch1224/batch1224.py): one SPY call or put worth $55 today, bought at the next open, 15 sessions to expiry, sale at +50% or at the close of the last session of the hold, one trade at a time, 2.5% cost each way and again at x1.5. Results in dollars on a $55 option.

Design is 2005 to 2017, as far as each index goes back. Validation 2018 to 2022, one look, only after a design pass. From 2023 on: not opened.

An idea stops at its first failure: n under 30, average not above zero, not above zero at x1.5 costs, t under 3.0, not better than random days by t 2, not better than the opposite option by t 2. A design pass is recomputed by a second agent before anything else is opened. A pass at validation still has to hold on real option closes (gate 9).

## Signals, at the close of session t

| Rule | Signal | Buy | Hold | Data from | Signal days |
|---|---|---|---|---|---|
| F1 the panic ends | VIX closes under VIX3M, the session before it closed at or above it | call | 12 | 2009-09 | 51 |
| F2 crash insurance is dear | SKEW in the top tenth of its past year | put | 12 | 2005 | 462 |
| F3 nervous underneath | VVIX in the top fifth of its past year while VIX is at or under its median | put | 5 | 2007 | 88 |
| F4 each stock on its own | 3-month implied correlation (COR3M) in the lowest tenth of its past year, VIX not in its own lowest tenth | put | 12 | 2006 | 243 |
| F5 a scare about the next days only | VIX9D over VIX in the top tenth of its past year while VIX is under VIX3M | call | 5 | 2011 | 116 |

"Past year" is the 252 sessions before that day, today left out.

Why each might work (from memory, no paper looked up). F1: forced sellers are done once near-term fear drops under longer-term fear. F2: people who pay up for crash insurance may know why. F3: large buyers of VIX calls move before VIX does. F4: when stocks are priced as if they move alone, one shock moves them all together. F5: traders overpay for a known event, and the relief after it lifts prices.

## Changed before any result
- F3 was VVIX over VIX in its top tenth, and F4 had no condition on VIX. 64% and 57% of their days were days with VIX in its lowest tenth, which is rule L3, already failed. As written above it is 19% and 0%.
- F3 holds 5 sessions instead of 12, because 12 left fewer than 30 trades.
- VVIX is not used before 2007. Its file has gaps in 2006 and three broken values (15.71, 57.01 and 36.14).

## Known limits
- F1 and F3 have about 31 to 40 trades. With results of about $38 either way, only an average near $20 a trade can reach t 3.0. A miss there is weak evidence.
- Cboe calculated part of these histories later, from the option prices of each day. When each index was first published was not looked up.
- SKEW: whether its close was out before the next open was not looked up. If F2 passes, it is run again one session later.

Data: closes from https://cdn.cboe.com/api/global/us_indices/daily_prices/ (file name, then _History.csv), pulled 2026-12-28, to 2026-12-24, saved in desk/lab/strategies/fear_indexes/indexes.csv.gz.

Checks: cutting the data off at 60 random dates changed none of 300 signal values.

## Amendment 1, 2026-12-28, after the design run and before any later year is opened
Design run: F1 to F4 fail, F5 clears every design gate (73 trades, 79% won, +14.32 on average, t 4.10, against random days t 2.87).

Fault found in the test, not in the rule: the price model takes VIX for every expiry. F5 picks exactly the days when the next 9 days are priced high against the next 30. The options it buys have about 21 days left, so in reality they cost more than the model says and lose that extra during the hold. This can make the pass.

Correction, fixed here before it is computed:
1. Sample: every saved real close (exit_rule/bars.csv.gz and drop_call/bars.csv.gz, 2018 to 2026) of an out-of-the-money SPY call with 8 to 20 sessions left and a price of at least $0.10. Prices only, no trade result of any rule is looked at.
2. Fit log(real implied vol / model implied vol) = a + b x log(VIX9D / VIX) of the same day, errors by expiry date.
3. In the test, multiply the model's vol by exp(b x (log(VIX9D / VIX) - its mean in that sample)). Closing prices use that day's value, opens and highs the value of the evening before. Days before 2011 have no VIX9D and stay as they are.
4. Run all five again. A rule goes on only if it clears every design gate with both prices, so the correction can take a pass away and never give one.
If F5 fails here, the verdict is that the pass came from the price model, and the later years stay closed.
