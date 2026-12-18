# Lessons (read by the planner and executor, best first)

- [id 1, score 2] Start with one reference run (no intervention) using dense early time points; it usually recovers most rates. Mean parameter error dropped from about 0.31 to 0.09 after this single run in the last calibration.
- [id 2, score 1] Intervene on hidden or unmeasured source species (e.g. a starting amount that drives production) with a knockdown or large boost. These runs isolate the parameters that a plain trajectory cannot separate, and the fitted error kept falling after each one.
- [id 4, score 1] When a species feeds the measured complex, a large boost (around 10x) of its starting amount was the most informative single intervention. Prefer boosts over knockdowns when the measured signal is small, because a knockdown can push the signal toward the noise floor.
- [id 5, score 1] An intervention can temporarily worsen the fit (a source knockdown raised parameter error), so refit after every run and judge the experiment by the change in parameter error, not by the design score predicted before running it.
- [id 6, score 1] Keep the stop rule conditional: stop early only when the largest relative change falls to a few percent across the last refit. If it is still tens of percent or more, spend the next run on the parameter that stays weakest, such as the one with the largest uncertainty.

# Removed lessons (not shown to the agent)

- [id 3, removed after m072] Stop once refits show the largest relative parameter change is small and the parameter error is low, rather than spending the full budget. Unused budget is fine if the fit is stable; keep the remaining budget for a clearly weak parameter only. (why: The stop rule never triggered: max relative change stayed large (0.489 at the end) and 3 parameters were still uncertain, so the full budget was used. The lesson's condition was not met, so it misled the framing; reworded to be conditional.)
