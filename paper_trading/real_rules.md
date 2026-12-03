# Real-money trade rules (set by the user, 2026-12-03)

1. Debit spreads only. No single long calls or puts.
2. At least 7 calendar days to expiry at entry.
3. Checks must pass clearly: trend, overseas and gamma all agree (3 of 3), none borderline. Plus reward/risk >= 1.0, each leg's spread <= 10% of mid, no major event before expiry unless the user explicitly accepts it.
4. Max loss $45 per trade including fees; total open real risk <= $160; kill switch at 3 losses in a row or weekly realized loss over $60.
5. Claude shows the exact spread, limit price and max loss; nothing is placed without the user's explicit yes for that order.

Account ending 8530 is limited margin with options Level 3 (checked 2026-12-03), so Claude can place 2-leg spreads directly after the user's yes. Earlier statements that multi-leg orders were rejected were out of date.
