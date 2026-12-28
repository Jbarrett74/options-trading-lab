---
name: my-trades
description: "Open real trades and the ledger. Use for how are we doing, did i make money, should i sell, hold or close, how good were your calls, update the ledger. Also for what an order is doing, what a trade can still lose, and how long it can wait. Not for new ideas (tomorrow), and not for a clear order such as sell it at 4.45, which needs no skill (playbook, section 4)."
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

No orders here. The order tools are off until the turn ends, so a question can never turn into a trade. If the user says yes to an order while this is running, stop, finish with the exact order in one line, and ask them to say yes to it once more. Only that second yes sends it. If it is not clear which trade they mean, or the market is shut, answer as in playbook section 4.

## Steps

1. **Pull.** `python3 tools/check_in.py --pulls` prints the exact calls with the contract ids filled in. Make them in one turn.
2. **Numbers.** `python3 tools/archive_pulls.py && python3 tools/check_in.py`. Add `--odds` when the question is sell, hold or close. Do not work these out by hand: a sell price is the bid for what we own and the ask for what we sold, and that has gone wrong before. `python3 tools/what_if.py` shows each open trade in dollars by stock price and date, starting from where the stock is now (a move under 0.3% since the option quote does not count), and the day half of the money is gone if it sits still. Use it for "what happens if", "how long can I wait" and every sell or hold question.
3. **What was already said.** STATUS.md section 2 has the advice given on each trade and the dated questions. Compare facts, not moods: what is different since then? If nothing is, the advice is the same, and say that it is.
4. **Why it moved.** `python3 tools/move_check.py TICKER` and one news search, when the stock moved more than a normal day since the last check or the user asks why.
5. **Swarm.** One checker with the question and the pull file in data/archive/robinhood, without your view. After a fill it checks the records against Robinhood's order list instead.
6. **Records.** If anything opened, filled or was cancelled since the last row, or the user said "update the ledger": also pull get_pnl_trade_history (span all, a shorter one hides old trades and brings false warnings), bring the files named in the playbook, section 4, step 6 up to date, and run `python3 tools/reconcile.py` until it says CLEAN with no ledger warning. An option that ran past its expiry gets an "expired" row, format at the top of tools/reconcile.py. Then the save-work skill.
7. **"How good are your calls".** `python3 tools/score_calls.py` counts every up or down call given to the user and how it turned out.

## Sell or hold

- Answer sell or hold first, then the reason.
- The plan was set at the buy: the sell order at the target, or the last sell day. A test on 196 real calls kept that rule (desk/results/exit_rule.md). Leaving the plan needs a new fact, not a bad day.
- Give both sides in dollars: what selling now brings, and what waiting costs if the stock goes nowhere (the "no change" row of the what-if table). Holding can lose all of it.
- A spread has no odds line. Use its what-if table and the middle price.
- The odds line assumes a fair option price and takes no view on direction. If it differs from the odds in STATUS.md, say which is newer and why they differ.
- A sale needs the user's yes for that sale. Name the contract and the worst price in the question.

## The answer

Under 120 words. One line per trade, then the total, then the call:

"XYZ call: paid $110, sells for $140, up $30. Sell order at $165 is waiting, +$55 if it fills. Last sell day Tue 1/12."

The numbers in that line are made up, take yours from the tools. They need no label, but the call and the reason for it do: [Certain], [Likely] or [Uncertain]. When the market is shut say how old the option price is, and if the stock has moved since, give the "at the next open" line too. End with a question only if there is something to decide today.

## Traps

- Per share against per contract: 2.93 is $293.
- "Still open" and "no fills" come from Robinhood's order list, never from STATUS.md.
- The sell order holds the contract. It has to be cancelled, with the user's yes, before any other sale.
- The investing account is read-only here, and nothing about it goes in this public repo.
