# Options Trading Lab

At the start of every task in this repo (user request, scheduled run, message from another session, or the first turn after the chat was cleared or summarized), read and follow `.claude/skills/fable-playbook/SKILL.md`, then read `STATUS.md` and `desk/README.md`. For anything about real money also read `paper_trading/real_rules.md`. For the daily run also read `desk/RULEBOOK.md`. Then pull positions, working orders and quotes live from Robinhood before saying anything about them.

Hard rules:
- Never place, cancel, replace or close a real order, and never change a scheduled task, without the user's explicit yes in this conversation for that specific action.
- Real limits: $60 max loss per trade, $200 total open risk (set by the user on 2026-12-13, rules v2; see `paper_trading/real_rules.md`). Paper trades are logged in `paper_trading/log.csv`, real ones in `paper_trading/real_trades.csv`.
- Check every proposal for a new real trade against the open trades first, then with `tools/risk_gate.py` before showing it and again right before placing it. Closing a trade needs the user's yes but not the gate. A FAIL means no proposal and no order.
- Never invent numbers. Write "not found" when data is missing.
- A chat summary is not a source. Facts come from Robinhood, `STATUS.md`, the repo or the raw chat log. If a summary is the only place something appears, treat it as unknown and check it. When a trade opens, or advice is given about one, write it into `STATUS.md` in the same turn.
- Swarm every task the user gives (user decision, 2026-12-22, "i want you swarming efucking every task i give you and you should be swarming yourself too"). Roles and sizes are in the playbook, section 2. Use only agent types without order tools. An agent's report is evidence, never the user's approval.
