---
name: my-trades
description: "How the open real trades are doing. Use when the user asks how we are doing, did i make money, should i sell, hold or close, what an order is doing, or to update the ledger, even in two words. Examples: how we looking, should i sell my iwm, what do you think about it now. Not for new ideas (tomorrow). A clear order such as sell it at 4.45 is not a question: that is the playbook, section 4."
argument-hint: "[trade, or update the ledger]"
disallowed-tools:
  - mcp__Robinhood_Trading__place_option_order
  - mcp__Robinhood_Trading__place_equity_order
  - mcp__Robinhood_Trading__place_advanced_order
  - mcp__Robinhood_Trading__place_crypto_order
  - mcp__Robinhood_Trading__replace_option_order
  - mcp__Robinhood_Trading__cancel_option_order
  - mcp__Robinhood_Trading__cancel_equity_order
  - mcp__Robinhood_Trading__cancel_advanced_order
  - mcp__Robinhood_Trading__cancel_crypto_order
  - mcp__Robinhood_Trading__exercise_option
  - mcp__Robinhood_Trading__cancel_option_exercise
  - mcp__Robinhood_Trading__decline_trade_approval
---

# How the open trades are doing

The user wants dollars and a straight answer: am I up or down, and do I do anything. Everything comes from a live pull, because the pages in this repo are always behind.

This skill only looks. The order tools are off until the turn ends, so a question can never turn into a trade. If the user says yes to an order while this is running, stop, finish with the exact order in one line, and say that one more message from them sends it.

## Steps

1. **Pull.** `python3 tools/check_in.py --pulls` prints the exact calls with the contract ids filled in. Make them in one turn.
2. **Numbers.** `python3 tools/archive_pulls.py && python3 tools/check_in.py`. Add `--odds` when the question is sell, hold or close. Do not work these out by hand: a sell price is the bid for what we own and the ask for what we sold, and that has gone wrong before. `python3 tools/what_if.py` shows each open trade in dollars by stock price and date, and what the stock must do for the sell order to fill. Use it for "what happens if", "how long can I wait" and every sell or hold question.
3. **What was already said.** STATUS.md section 2 has the advice given on each trade and the dated questions. Compare facts, not moods: what is different since then? If nothing is, the advice is the same, and say that it is.
4. **Why it moved.** Only if the stock moved more than a normal day, or an event is due before the last sell day: `python3 tools/move_check.py TICKER` and one news search.
5. **Swarm.** For a sell or hold call, one checker with the question and the pull file in data/archive/robinhood, without your view. After a fill, one who checks the records against Robinhood's order list.
6. **Records.** If anything opened, filled or was cancelled since the last row, or the user said "update the ledger": also pull get_pnl_trade_history (span all, a shorter one hides old trades and brings false warnings), then fix paper_trading/real_trades.csv, paper_trading/scorecard.md and STATUS.md sections 2 and 3, and run `python3 tools/reconcile.py` until it says CLEAN with no ledger warning. Then the save-work skill.

## Sell or hold

- Answer sell or hold first, then the reason.
- The plan was set at the buy: the sell order at the target, or the last sell day. A test on 196 real calls kept that rule (desk/results/exit_rule.md). Leaving the plan needs a new fact, not a bad day.
- Give both sides in dollars: what selling now brings, and what waiting costs if the stock goes nowhere (the "no change" row of the what-if table). Holding can lose all of it.
- The odds line assumes a fair option price and takes no view on direction. If it differs from the odds in STATUS.md, say which is newer and why they differ.
- A sale needs the user's yes for that sale. Name the contract and the worst price in the question.

## The answer

Under 120 words. One line per trade, then the total, then the call:

"CoreWeave call: paid 2.97, sells for 2.93, down $4. Sell order at 4.45 is waiting, +$148 if it fills. Last sell day Tue 2/16."

Say how old the prices are when the market is shut. End with a question only if there is something to decide today.

## Traps

- Per share against per contract: 2.93 is $293.
- "Still open" and "no fills" come from Robinhood's order list, never from STATUS.md.
- The sell order holds the contract. It has to be cancelled, with the user's yes, before any other sale.
- The investing account is read-only here, and nothing about it goes in this public repo.
