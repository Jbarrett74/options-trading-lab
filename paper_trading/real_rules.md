# Real-money rules (current as of 2026-12-23)

Every rule says who set it. A rule is the user's only with a quote and a date. The older layered version is docs/real_rules_history.md, and v1 is paper_trading/real_rules_v1_2026-12-03.md. The saved chat starts 2026-11-27, so anything older has no quote.

## Set by the user
- Max loss $60 per trade including fees. Total open real risk $200. (2026-12-13, "bigger budget 60 and 200". "Including fees" is Claude's wording.)
- Claude picks the size of each small trade, up to that $60. (2026-12-22, "when did i say it had to be 30 it can be whatever you think". Keeping $60 as the top is Claude's reading.)
- Every real order needs the user's yes for that order. (2026-12-13, "yes" to Claude's question asking exactly that. Again 2026-12-19, "require explicit approval for each real order and recheck quotes and risk at action time".) Research, backtests and paper trades need no yes.
- Check every proposal against what is already open, the loss pause and the kill switch. Stale or missing data means no proposal. (2026-12-19, "open and correlated worst-case exposure, loss-streak pause and kill switch on every proposal; fail closed on stale or missing inputs and never silently relax a rule")
- Small real trades, not paper picks first. (2026-12-18, "Small real trades")
- Single calls and puts only for now, no spreads, kept simple. (2026-12-22, "just for now i want to do single calls and puts") This replaced 2026-12-03, "Use spreads with at least a week left, only when the checks pass clearly". The open IWM put spread is not affected.
- Option trades may be on any big, heavily traded stock or fund, not only SPY, QQQ, IWM. (2026-12-23, "Make the three changes" and "yes", to Claude's question "Want me to open your option trades to any big, heavily traded stock or fund, allow two small trades at once, and change the weekday 10:07am run to send you one idea every market day, all within the same $60 and $200 limits?")
- Two small trades open at a time, max loss $60 each including fees. (2026-12-23, same yes. It was one at a time.)
- One idea every market day, sent by the weekday 10:07am run. (2026-12-23, same yes.)
- Gamma checks stay in. (2026-12-13, "yes with gamma checks") The daily map is SPY only. (2026-12-15, "cut the daily map to SPY only") For any other ticker, say there is no map.
- A strategy that passes the test may trade without a yes per order. (2026-12-15, "if you see it passes change CLAUDE.md to not have that be a hard rule") The 12/19 words above are later and stricter, so Claude asks once more before using this. Nothing has passed. See desk/notes/2026-12-15_autonomy_condition.md.

## Offered by Claude, picked by the user (2026-12-18, the "Small real trades" option)
- Sold at +50% of the debit or on a set date, both fixed before entry.
- Every trade goes on paper_trading/scorecard.md.
- The option also said one trade at a time and $30. The user replaced the $30 on 2026-12-22 and the one on 2026-12-23.

## Claude's defaults (the user can change or strike any of them)
- The IWM put spread opened 2026-12-15 does not count toward the two small trades. The user saw both risks added up on 12/18 but was never asked about this exception. It let the 278 call through on 12/22. On 12/23, before the yes, Claude told the user the call may hold the only slot.
- What "big, heavily traded" means: at least $10 billion in size and 1 million shares traded a day, and for the option a bid/ask gap of 10% or less and open interest of 500 or more. Figures over 4 days old or missing mean no. SPY, QQQ and IWM skip this size, volume and liquidity check. One bought call or put only goes for every ticker, those three included. The risk gate enforces all of it.
- What the daily idea is: the best of 6 to 12 candidates in tools/idea_odds.py, marked TAKE or SKIP by the tool, logged in desk/ideas.csv either way. No stock that reports earnings on or before the last sell date, which the gate checks too. Only a TAKE that passes the risk gate ends in an order question. The user can still ask for a SKIP. On 234 past IWM and SPY options the tool never said TAKE, so expect SKIP on most days.
- On the set sell date Claude asks, and sells only after a yes.
- The kill switch is this pause: no new real trades for the rest of the week (Monday to Friday) after 3 losses in a row or after $120 realized loss in a week. tools/risk_gate.py works it out from Robinhood's fills. The 3 and an older $60 week were in the rules by 11/20, and who set them is not found. On 12/13 Claude made the $60 into $120 without saying so.
- No naked options. A bought call or put can lose only its price plus fees.
- Every proposal says it has no proven edge, with the odds, the max loss and the max gain. After 20 small trades, look at the total and decide whether to go on.
- Quotes at most 15 minutes old to show a trade, 1 minute old to place it.
- Fees counted at $0.04 per contract per leg each way in tests and the risk gate. Robinhood really charges about $0.02, and the open trades are shown with that.

## One-time exceptions on record
- OVR-2026-12-21-01, user, 2026-12-21, "you can raise the cap to 60": for one SPY 733/734 call spread that was never placed. No longer needed.
- OVR-2026-12-24-01, user, 2026-12-24 about 10:35am ET, "ececute coreweave forget about the limits", after Claude named the CoreWeave (CRWV) Feb 19 2027 70 call at $2.97 and said only the $60 and $200 limits blocked it. Covers that one trade, one contract, bought at 2.97 at 10:36am ET (order 6b2d3bec). Claude reads it as one time only, so $60 and $200 stay for every other trade.
