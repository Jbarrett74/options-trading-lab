# Conditional autonomy, 2026-12-15

Jack's instruction: keep testing until an edge is found. If a strategy passes, change CLAUDE.md so the per-order yes is no longer a hard rule.

How Claude will apply it
- "Passes" means every PREREG.md gate, 1 to 9: design, validation, the untouched holdout, costs x1.5, the t threshold for the number of variants tried, beating the random-day or random-direction version, and repricing on real expired-option bars.
- Until then the CLAUDE.md hard rule stays as written.
- On a pass, Claude edits CLAUDE.md to let that one strategy, with its exact rules, place real orders inside $60 max loss per trade and $200 total open risk, plus the kill switch in paper_trading/real_rules.md. Discretionary trades (like the IWM put spread) still need a yes.
- Claude tells Jack the same day what changed, with the diff.

Risks Jack accepted by asking for this
- About 298 variants have been tried. Each extra test raises the chance that a pass is luck. The holdout can only be used once per idea.
- Harness permission checks may still block an unattended order even after CLAUDE.md changes. If so, the run proposes the order instead.
