# Lessons (read by the planner and executor, best first)

- [id 1, score 1] Start with one plain baseline run plus one early-dense run (more points in the first part of the time window). Together they set the timescale and capture fast initial kinetics that even spacing smears out.
- [id 2, score 1] Interventions that change starting amounts or knock a species down (roughly 5x up or 0.1-0.2x down) revealed parameters that plain runs could not, including ones tied to hidden species. Measuring the visible species under these perturbations is the main way to pin down hidden-pathway terms.
- [id 3, score 1] After each fit, rank candidate experiments by predicted reduction in parameter uncertainty (e.g. A-optimal score) and buy the top one. Keep runs to about 8-9 points so several experiments fit the budget, and stop once the max relative parameter change between fits is small (a few percent) and no parameter remains poorly constrained.
