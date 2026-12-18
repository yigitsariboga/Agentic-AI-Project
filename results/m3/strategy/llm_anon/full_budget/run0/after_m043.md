# Lessons (read by the planner and executor, best first)

- [id 2, score 4] Interventions that change starting amounts or knock a species down (roughly 5x up or 0.1-0.2x down) revealed parameters that plain runs could not, including ones tied to hidden species. Measuring the visible species under these perturbations is the main way to pin down hidden-pathway terms.
- [id 3, score 4] After each fit, rank candidate experiments by predicted reduction in parameter uncertainty (e.g. A-optimal score) and buy the top one. Keep runs to about 8-9 points so several experiments fit the budget, and stop once the max relative parameter change between fits is small (a few percent) and no parameter remains poorly constrained.
- [id 1, score 3] Start with one plain baseline run plus one early-dense run (more points in the first part of the time window). Together they set the timescale and capture fast initial kinetics that even spacing smears out.
- [id 5, score 3] Plan the budget from the cost formula (fixed overhead plus cost per measured species per point) and count how many runs fit before starting. Pick points-per-run so that the planned number of runs uses nearly all of the budget, and fit the final run into any leftover budget.
- [id 6, score 3] Do not treat a large max-relative-parameter-change between fits as a reason to keep going forever. Poorly identified parameters keep it large. Track prediction error on candidate new experiments and the per-parameter uncertainty ranking instead, and stop when those stop improving.
- [id 7, score 2] Price runs before planning: a run with 10 points costs more than one with 8 points, so a 10-point baseline can throw off a budget plan built on 8-point runs. Use the planned point count consistently, or recompute the run count after any deviation.
- [id 8, score 2] When choosing between raises and knockdowns, rank them by predicted error reduction after each fit. In this run, large raises of the hidden-pathway start amounts and a knockdown of a mid-pathway visible species produced the biggest improvements, so these should be tried early.
- [id 4, score 1] Do not spend two runs on unperturbed baselines. (Superseded by lesson 1: one plain baseline plus one early-dense run is acceptable, then move to perturbations.)
- [id 10, score 1] A single refit after a strong perturbation can look worse (chi2 and parameter error rose after a large hidden-species raise). Judge a perturbation by the fits after the next one or two runs, not by the immediate fit.
- [id 11, score 1] Do not rely on one headline metric. Track both held-out prediction error on candidate experiments and per-parameter uncertainty, since parameter-change metrics can stay large while the fit is actually improving.
- [id 12, score 1] Early-dense runs and large raises (about 5-10x) of starting amounts are the most informative pairs in this setup. Use them early, then fill any gaps with a final run sized to the leftover budget.

# Removed lessons (not shown to the agent)

- [id 9, removed after m043] Size the final run to the leftover budget and place its points where earlier runs left the time window uncovered, using whichever spacing covers that gap. (why: The final run was early-dense, not even-spaced, so this lesson was not followed. It is also not clearly useful here since the final run still helped.)
