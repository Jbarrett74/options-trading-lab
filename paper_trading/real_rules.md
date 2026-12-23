# Real-money rules (current as of 2026-12-22)

Every rule says who set it. A rule is the user's only with a quote and a date. The older layered version is docs/real_rules_history.md, and v1 is paper_trading/real_rules_v1_2026-12-03.md. The saved chat starts 2026-11-27, so anything older has no quote.

## Set by the user
- Max loss $60 per trade including fees. Total open real risk $200. (2026-12-13, "bigger budget 60 and 200". "Including fees" is Claude's wording.)
- Claude picks the size of each small trade, up to that $60. (2026-12-22, "when did i say it had to be 30 it can be whatever you think". Keeping $60 as the top is Claude's reading.)
- Every real order needs the user's yes for that order. (2026-12-13, "yes" to Claude's question asking exactly that. Again 2026-12-19, "require explicit approval for each real order and recheck quotes and risk at action time".) Research, backtests and paper trades need no yes.
- Check every proposal against what is already open, the loss pause and the kill switch. Stale or missing data means no proposal. (2026-12-19, "open and correlated worst-case exposure, loss-streak pause and kill switch on every proposal; fail closed on stale or missing inputs and never silently relax a rule")
- Small real trades, not paper picks first. (2026-12-18, "Small real trades")
- Single calls and puts only for now, no spreads, kept simple. (2026-12-22, "just for now i want to do single calls and puts") This replaced 2026-12-03, "Use spreads with at least a week left, only when the checks pass clearly". The open IWM put spread is not affected.
- Gamma checks stay in. (2026-12-13, "yes with gamma checks") The daily map is SPY only. (2026-12-15, "cut the daily map to SPY only") For any other ticker, say there is no map.
- A strategy that passes the test may trade without a yes per order. (2026-12-15, "if you see it passes change CLAUDE.md to not have that be a hard rule") The 12/19 words above are later and stricter, so Claude asks once more before using this. Nothing has passed. See desk/notes/2026-12-15_autonomy_condition.md.

## Offered by Claude, picked by the user (2026-12-18, the "Small real trades" option)
- One small trade open at a time, max loss $60 including fees. (The option said $30. The $60 replaced it on 2026-12-22.)
- Sold at +50% of the debit or on a set date, both fixed before entry.
- Every trade goes on paper_trading/scorecard.md.

## Claude's defaults (the user can change or strike any of them)
- The IWM put spread opened 2026-12-15 does not count toward one at a time. The user saw both risks added up on 12/18 but was never asked about this exception. It let the 278 call through on 12/22.
- Tickers SPY, QQQ, IWM for every real trade. The user confirmed those three for the daily routine (12/13) and said any ticker for one trade (11/27). On 2026-12-23 the user objected: "You have not given me a single good trade since we have started using only IWM, SPY, and QQQ and things like that." Claude asked for a yes to open the list and to allow two small trades at once. Until that yes, both rules stand.
- On the set sell date Claude asks, and sells only after a yes.
- The kill switch is this pause: no new real trades for the rest of the week (Monday to Friday) after 3 losses in a row or after $120 realized loss in a week. tools/risk_gate.py works it out from Robinhood's fills. The 3 and an older $60 week were in the rules by 11/20, and who set them is not found. On 12/13 Claude made the $60 into $120 without saying so.
- No naked options. A bought call or put can lose only its price plus fees.
- Every proposal says it has no proven edge, with the odds, the max loss and the max gain. After 20 small trades, look at the total and decide whether to go on.
- Quotes at most 15 minutes old to show a trade, 1 minute old to place it.
- Fees counted at $0.04 per contract per leg each way in tests and the risk gate. Robinhood really charges about $0.02, and the open trades are shown with that.

## One-time exceptions on record
- OVR-2026-12-21-01, user, 2026-12-21, "you can raise the cap to 60": for one SPY 733/734 call spread that was never placed. No longer needed.
