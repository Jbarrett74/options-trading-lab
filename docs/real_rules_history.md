# Old real-money rules (kept for lookups, replaced 2026-12-22)

The current rules are in paper_trading/real_rules.md. This older version filed some of Claude's rules under the user's name.

## Real-money rules v2 (set by the user, 2026-12-13)

The v1 rules (2026-12-03) are archived in real_rules_v1_2026-12-03.md and no longer apply. The user asked to start over.

User decisions, 2026-12-13
1. Claude runs research, backtests and paper trading on its own. Every real order still needs the user's explicit yes for that order, in conversation.
2. Max loss $60 per trade including fees. Total open real risk $200.
3. Strategies come from the user's GitHub repo lists (research/github_quant_bots_2026-11-23.md and research/github_spy_index_repos_2026-11-30.md) plus Claude's own designs. Tickers SPY, QQQ, IWM. Gamma checks stay in.
4. A strategy may be proposed for real money only after it passes desk/PREREG.md.

Proposed by Claude (limits only, they never allow more risk; the user can strike them)
- Kill switch: stop proposing real trades for the rest of the week after $120 realized loss in a week (two max losses), or after 3 losses in a row.
- Defined-risk structures only (verticals, condors). No naked options. Level 3 account ending 8530.

Small real trades (user decision, 2026-12-18, chosen over paper-only picks)
- The user chose "Small real trades" after seeing the all-time record (realized +$26, about -$11 with the open IWM spread).
- One small trade open at a time, max loss $60 including fees (raised from $30 on 2026-12-22, see "Size of small trades" below). The existing IWM spread is outside this count. Total open real risk stays under $200.
- Tickers SPY, QQQ, IWM unless the user says otherwise. Debit spreads or other defined-risk structures only.
- Exits fixed before entry: a take-profit at +50% of the debit (a GTC order, placed only with the user's yes), and a time-stop date. The daily run flags the time stop as the first action item that morning, and Claude sells only after the user's yes in chat.
- These are bets with no proven edge. Claude says so on every proposal, with odds, max loss and max gain. Every trade goes on paper_trading/scorecard.md. After 20 of these trades, judge the sleeve on its total.
- The kill switch above still applies (3 losses in a row, or $120 realized loss in a week, stops new proposals for the rest of that week).
- CLAUDE.md is unchanged: every real order still needs the user's explicit yes for that order.

Cap changes recorded for a single trade
- OVR-2026-12-21-01, user decision, 2026-12-21 6:15pm ET, in chat "you can raise the cap to 60". The $30 small-trade cap is $60 including fees for the SPY 733/734 call spread exp 2027-01-08 only (proposal id SPY-733-734C-20270108). Every other small trade keeps the $30 cap (true until 2026-12-22, when the cap became $60 for all of them). One small trade at a time, the +50% take-profit, the time stop, the $60 per-trade limit, the $200 total limit and the kill switch all still apply. This raises the cap only. The order still needs its own yes.

Preference for now (user decision, 2026-12-22 12:34pm ET, in chat "just for now i want to do single calls and puts")
- New proposals are single long calls or puts only, no spreads, until the user says otherwise. Keep the explanation short and simple.
- Nothing else changes: one small trade at a time, the +50% take-profit, the time stop, $60 per trade, $200 total and the kill switch. A long call or put can lose no more than its price plus fees, so it is a defined-risk trade.
- The open IWM 253/251 put spread is not affected.

Size of small trades (user decision, 2026-12-22 12:43pm ET, in chat "when did i say it had to be 30 it can be whatever you think")
- The $30 cap was Claude's number. It was part of the "small real trades" option the user picked on 2026-12-18, and the user never set it. It is dropped.
- Claude picks the size of each small trade, up to the user's own limit of $60 per trade including fees. Going above $60 needs the user to say so.
- Unchanged: $200 total open risk, one small trade at a time, the +50% take-profit, the time stop and the kill switch.
- This is about size only. Every real order still needs its own yes.
