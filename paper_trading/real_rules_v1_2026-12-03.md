# Real-money trade rules (set by the user, 2026-12-03)

1. Debit spreads only. No single long calls or puts.
2. At least 7 calendar days to expiry at entry.
3. Checks must pass clearly: trend, overseas and gamma all agree (3 of 3), none borderline. Plus reward/risk >= 1.0, each leg's spread <= 10% of mid, no major event before expiry unless the user explicitly accepts it.
4. Max loss $45 per trade including fees; total open real risk <= $160; kill switch at 3 losses in a row or weekly realized loss over $60.
5. Claude shows the exact spread, limit price and max loss; nothing is placed without the user's explicit yes for that order.

Account ending 8530 is limited margin with options Level 3 (checked 2026-12-03), so Claude can place 2-leg spreads directly after the user's yes. Earlier statements that multi-leg orders were rejected were out of date.

## User decisions, 2026-12-09
- The 12/11 government funding deadline is accepted as an event before a 12/18 expiry (user: "accept the deadline"). FOMC 12/9 and CPI 12/10 still block entries until they have passed.
- Daily runs bring both bearish (put debit) and bullish (call debit) candidates (user: "bearish and bullish both").

## Kill switch status
- TRIPPED for the week of 2026-12-07: realized this week -$76.04 (NVDA 170/172 closed 12/8), over the $60 weekly limit. Two real losses in a row (SPY 755C -28.04, NVDA -76.04). By rule 4, no new real trades until Monday 2026-12-14 unless the user explicitly overrides it in conversation. Daily runs this week propose paper trades only.
