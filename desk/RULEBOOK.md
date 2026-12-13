# Rulebook v2 (2026-12-13)

Replaces the v1 rules (paper_trading/real_rules_v1_2026-12-03.md). Money limits live in paper_trading/real_rules.md. The test bar lives in desk/PREREG.md. This file says how a trading day runs.

## 1. What can trade
- Real money: only strategies in the "ready" stage on the desk, meaning they passed every PREREG gate including 20 paper trades. Today: none.
- Paper: any strategy in the "paper" stage, plus the gamma forward test.
- Research: everything else.

## 2. Limits (from the user, 2026-12-13)
- $60 max loss per trade including fees. $200 total open real risk.
- Claude asks before every real order and places nothing without the user's yes for that order.
- Kill switch (proposed by Claude): stop proposing real trades for the week after $120 realized loss in the week or 3 losses in a row.
- Defined risk only. No naked options.

## 3. The daily run (weekdays, about 10:08am ET)
1. git pull. Read this file, STATUS.md, desk/README.md and the desk notes (ArtifactData list on collection "notes" of the desk artifact). Answer any new note from Jack in the desk notes.
2. Real account: positions and working orders (read-only). Mark anything open. Open real risk goes in meta/status.
3. Market inputs: SPY/QQQ/IWM quotes and daily bars, VIX, events today and before each candidate's expiry.
4. Gates: desk/lab/strategies/regime/gates.py gates_for(today) once it exists. Gamma: desk/lab/gamma/PULL.md then gamma_check.py, logged to desk/lab/gamma/log.csv every day, trade or not.
5. Strategies: for each paper or ready strategy, apply its exact rules from desk/specs. A trade happens only if every rule of that strategy is met. No discretion, no "close enough".
6. Paper trades go in paper_trading/log.csv with conservative fills, the gamma reading and the gate states.
7. A ready strategy's signal becomes a proposal: exact legs, limit, max loss, max gain, expiry and the rule that fired. Write it to the desk "proposals" collection and to the chat. Nothing is placed without Jack's yes.
8. Update the desk (strategies, status), commit and push, report in under 15 lines.

## 4. Exits
- Each strategy's exits come from its spec (target, stop, time). Paper trades follow them exactly.
- Real positions: Claude never closes, cancels or replaces without Jack's yes on that exact action, except a pre-agreed exit order that Jack approved together with the entry.

## 5. Changing the rules
- Jack can change any rule in chat or in a desk note. Claude records the change here with the date.
- Claude can propose a change but cannot make it alone. A strategy's rules never change after its validation run. A new version is a new strategy and starts at the spec stage.

## Changes
- 2026-12-13: created (rules v2).
