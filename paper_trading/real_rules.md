# Real-money rules (current as of 2026-12-22)

Every rule says who set it. A rule is the user's only with a quote and a date. The older layered version is in docs/real_rules_history.md, and v1 is paper_trading/real_rules_v1_2026-12-03.md.

## Set by the user
- Max loss $60 per trade including fees. Total open real risk $200. (2026-12-13, "bigger budget 60 and 200". "Including fees" is Claude's wording.)
- Claude picks the size of each small trade, up to that $60. (2026-12-22, "when did i say it had to be 30 it can be whatever you think". Keeping $60 as the top is Claude's reading.)
- Every real order needs the user's yes for that order. (2026-12-13, "yes" to Claude's question asking exactly that. Again 2026-12-19, "require explicit approval for each real order and recheck quotes and risk at action time".) Research, backtests and paper trades need no yes.
- Check every proposal against what is already open, the loss pause and the kill switch. Stale or missing data means no proposal. (2026-12-19, "open and correlated worst-case exposure, loss-streak pause and kill switch on every proposal; fail closed on stale or missing inputs and never silently relax a rule")
- Small real trades, not paper picks first. (2026-12-18, "Small real trades")
- Single calls and puts only for now, no spreads, kept simple. (2026-12-22, "just for now i want to do single calls and puts") The open IWM put spread is not affected.
- Gamma checks stay in. (2026-12-13, "yes with gamma checks") The daily map is SPY only. (2026-12-15, "cut the daily map to SPY only") For any other ticker, say there is no map.
- A strategy that passes the test may trade without a yes per order. (2026-12-15, "if you see it passes change CLAUDE.md to not have that be a hard rule") Claude reads "passes" as every gate in desk/PREREG.md and keeps the money limits. Nothing has passed. See desk/notes/2026-12-15_autonomy_condition.md.

## Offered by Claude, picked by the user
- Tickers SPY, QQQ, IWM for real trades. (2026-12-13)
- One small trade open at a time, max loss $60 including fees. The IWM put spread opened 2026-12-15 is outside this count. (2026-12-18, part of the "Small real trades" option. The $60 replaced $30 on 2026-12-22.)
- Exits are set before entry: a sell order at +50% of the debit, and a last date to sell. On that date Claude asks, and sells only after the user's yes. (2026-12-18, same option)
- Every trade goes on paper_trading/scorecard.md. (2026-12-18, same option)

## Claude's defaults (the user can change or strike any of them)
- The pause numbers: no new real trades for the rest of the week after 3 losses in a row or after $120 realized loss in a week. The user asked for a pause and a kill switch, not for these numbers. The weekly number was $60 until Claude doubled it on 2026-12-13 without saying so.
- No naked options. A bought call or put can lose only its price plus fees.
- Every proposal says it has no proven edge, with the odds, the max loss and the max gain. After 20 small trades, judge the total.
- Fees counted at $0.04 per contract per leg each way (Robinhood really charges about $0.02).

## One-time exceptions on record
- OVR-2026-12-21-01, user, 2026-12-21, "you can raise the cap to 60": for one SPY 733/734 call spread that was never placed. No longer needed.
