# One-day jumps in single stocks: does anything at the close tell which way to bet the next morning? (written 2026-12-25, before any result)

The user asked on 12/25 for one-day trades. Everything tested so far was on index funds. This is the same question on about 165 heavily traded stocks and funds.

## Data
- Daily open, high, low, close and volume from Robinhood, December 2021 to 12/23/2026, for the names in the desk's wide list. The list was picked by what is popular now, so calls look better than they should. For that reason every rule is also compared with buying the same thing on every name that morning.
- Design: entries 2022-03-01 to 2024-12-31. Holdout: 2025-01-02 to 2026-12-22, read once.

## The trade
- Seen at the close of day t, bought at the open of day t+1. One call or one put, strike at the open price, 10 calendar days left.
- Option price from the Black-Scholes formula at the average of the stock's own last 20 and 60 day volatility. Gap between bid and ask 4% of the price. $0.04 fees each way on a contract.
- Day trade: sell at +50% if the day's best price reaches it, otherwise at the close of day t+1. Second version: the same with up to three sessions.
- The wildest day of each quarter in each stock is not held through, because it is usually the earnings report and a real option would cost more before it. A second line keeps those days.

## Signals (14, each followed and faded, each held 1 or 3 sessions, 56 rules)
1. Up 2 daily standard deviations or more. 2. Down 2 or more.
3. Highest close in 20 days. 4. Lowest close in 20 days. 5. Highest close in 252 days.
6. Opens 0.75 standard deviations or more above the close. 7. Opens 0.75 or more below.
8. Twice the usual volume on an up day. 9. Twice the usual volume on a down day.
10. Three up days in a row. 11. Three down days in a row.
12. Among the 10 strongest names over 5 days. 13. Among the 10 weakest.
14. Narrowest range in 7 days, direction by the 20 day average.

## Pass
Results are averaged per day first, then across days. All of: design average above zero after costs with t at least 3.0, and better than buying every name that morning with t at least 3.0. Holdout both above zero with t at least 2.0. At least 100 days with a trade in each period.

## What the answer changes
- Nothing passes: Monday's idea is picked for size of move against price paid, not for direction, and is sent as "no proven edge".
- Something passes: it is modeled money only, so it is repeated on real old option prices and by a second agent before any use.
