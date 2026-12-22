# Conditional autonomy, 2026-12-15

The user's words, 2026-12-15: "if you see it passes change CLAUDE.md to not have that be a hard rule i want you to test everything until you find an edge". The definition of a pass below is Claude's. The user was told it that day and did not comment.

How Claude will apply it
- "Passes" means every PREREG.md gate, 1 to 9: design, validation, the untouched holdout, at least 100 trades, costs x1.5, the t threshold for the number of variants tried, the bankroll test, 20 paper trades, beating the random-day or random-direction version, and repricing on real expired-option bars. One confirming rerun comes before any change to CLAUDE.md.
- Until then the CLAUDE.md hard rule stays as written.
- On 2026-12-19 the user asked for "explicit approval for each real order". That is later and stricter, so on a pass Claude asks once more before changing anything (added 2026-12-22).
- On a pass, Claude edits CLAUDE.md to let that one strategy, with its exact rules, place real orders inside $60 max loss per trade and $200 total open risk, plus the kill switch in paper_trading/real_rules.md. Discretionary trades (like the IWM put spread) still need a yes.
- Claude tells the user the same day what changed, with the diff.

Risks Claude sees (the user has not commented on them)
- About 335 variants had been tried by 2026-12-22. Each extra test raises the chance that a pass is luck. The holdout can only be used once per idea.
- Harness permission checks may still block an unattended order even after CLAUDE.md changes. If so, the run proposes the order instead.
