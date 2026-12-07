# Today's real-priced SPY 712/711 put spread, replayed on every Monday since 2000 (2026-12-07)

Data 2000-01-03 to 2026-04-09. Debit fixed at today's real conservative price, 0.36 + $0.08 fees, strikes scaled to spot. Hold to the Friday of the next week. Today's RV20 (SPY daily closes) is 27.0%. RV bucket = Mondays with RV20 between 20.2% and 33.7%.

Each cell: trades / win rate / average P&L in $ per spread / t-stat with n halved for overlap.

| Filter | All years | 2000-2017 | 2018+ |
|---|---|---|---|
| No filter | 1168 / 20% / -16.27 / -9.94 | 795 / 19% / -16.40 / -8.29 | 373 / 20% / -16.01 / -5.49 |
| Trend down (below SMA20 and SMA50) | 340 / 27% / -9.19 / -2.70 | 249 / 26% / -9.80 / -2.49 | 91 / 29% / -7.51 / -1.11 |
| RV bucket like today | 190 / 30% / -6.04 / -1.28 | 125 / 31% / -4.82 / -0.82 | 65 / 28% / -8.39 / -1.06 |
| Trend down + RV bucket | 92 / 33% / -3.39 / -0.49 | 59 / 32% / -3.75 / -0.43 | 33 / 33% / -2.75 / -0.23 |
| Post-CPI Monday (2022+) | 39 / 28% / -8.98 / -0.90 | 0 / - / - / - | 39 / 28% / -8.98 / -0.90 |
| Post-CPI + trend down (2022+) | 15 / 40% / +3.92 / +0.21 | 0 / - / - / - | 15 / 40% / +3.92 / +0.21 |

Break-even win rate is about 36% (risk $36.08 to make $63.92). A positive average with t above 2 in both periods would be evidence of an edge. Anything else is not.

Caveats: the 0.36 price reflects today's implied vol. In calm years the same strikes would have cost less, so the no-filter and trend rows overstate the cost in low-vol periods and the RV bucket row is the fairer comparison. Holding to expiry differs from the real exit rule. Overseas and gamma checks are not in the data.
