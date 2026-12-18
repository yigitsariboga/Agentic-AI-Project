# Lessons (read by the planner and executor, best first)

- [id 1, score 4] Start with one reference run (no intervention) using dense early time points. It is a cheap baseline, but on its own it usually leaves large uncertainty (tens of percent), so plan interventions right after it.
- [id 2, score 4] Intervene on hidden or unmeasured source species (e.g. a starting amount that drives production) with a knockdown or large boost. These runs isolate the parameters that a plain trajectory cannot separate, and the fitted error kept falling after each one.
- [id 4, score 4] When a species feeds the measured complex, a large boost (around 10x) of its starting amount was the most informative single intervention. Prefer boosts over knockdowns when the measured signal is small, because a knockdown can push the signal toward the noise floor.
- [id 5, score 3] Refit after every run and judge each experiment by the change in parameter error, not the predicted design score. Interventions can sometimes worsen the fit, so check.
- [id 7, score 3] Use the design-score sensitivity ranking to choose the intervention: in this run the predicted reduction for boosting the measured product species matched the real gain, so trust the ranking when the top option is a boost of a measured species.
- [id 8, score 3] Small, cheap targeted runs (about 5 points on one measured species) late in the budget can still cut error noticeably. Save roughly 10-15 budget units for a final refinement run instead of spending everything on 35-cost runs.
- [id 9, score 3] Each 15-point, two-species run costs about 35 units, so five such runs exhaust a 150 budget quickly. Prefer fewer full runs and more reduced-point runs aimed at the parameters that still have the largest relative uncertainty.
- [id 10, score 2] A plain reference run can make the fit worse before interventions help, so do not treat the baseline's refit error as progress. Move to interventions quickly.
- [id 11, score 2] Alternate interventions across different hidden or measured source species instead of repeating one type. Each new source gave a fresh drop in error.
- [id 12, score 2] A rising chi2 per point after an intervention is not by itself a sign of a bad run. Judge the run by parameter error after refit, not by chi2.
- [id 6, score 1] Keep the stop rule conditional: stop early only when the largest relative change falls to a few percent across the last refit. If it is still tens of percent or more, spend the next run on the parameter that stays weakest, such as the one with the largest uncertainty.
- [id 13, score 1] Choose the intervention that boosts a hidden source feeding the measured system first, since it gave the largest error drop right after the baseline.
- [id 14, score 1] Match the measured species to the intervention: a boosted run measuring only the species downstream of the boosted source is cheap and targeted, and works well for late refinement.
- [id 15, score 1] Spend the largest share of the budget on the first few interventions (full-point runs) and keep a small reserve (about 5 to 10 percent) for late cheap targeted runs on the weakest parameter.

# Removed lessons (not shown to the agent)

- [id 3, removed after m072] Stop once refits show the largest relative parameter change is small and the parameter error is low, rather than spending the full budget. Unused budget is fine if the fit is stable; keep the remaining budget for a clearly weak parameter only. (why: The stop rule never triggered: max relative change stayed large (0.489 at the end) and 3 parameters were still uncertain, so the full budget was used. The lesson's condition was not met, so it misled the framing; reworded to be conditional.)
