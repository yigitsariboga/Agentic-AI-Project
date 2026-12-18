# Lessons (read by the planner and executor, best first)

- [id 2, score 2] Do not treat a small max_relative_change between fits as proof of convergence. Refit after every run and track parameter error or prediction error on held-out interventions, not only the fit change.
- [id 3, score 1] Spread the budget over about 5-6 distinct interventions (baseline, each species raised, each species knocked down) with 6-8 points each. Keep a final run of about 9 points for whichever intervention is most promising, rather than always capping at 8.
- [id 4, score 1] A baseline run with no intervention can worsen the fit (parameter error rose from 0.344 to 0.611 after the first run), since it constrains only some parameters. Do not spend a large share of the budget on the baseline alone. Pair it early with a raised-amount run.
- [id 5, score 1] When one species feeds several saturating terms, a 5x raise of that species or of another species not yet raised can give the largest gain in both parameter and prediction error (prediction error fell from 0.784 to 0.131 on the final run). Plan at least one raise per species that has not yet been raised.
- [id 6, score 1] Keep a small reserve (about 20-25) for a final run aimed at the parameter with the largest remaining uncertainty. Its outcome can be the biggest single improvement, so do not spend the whole budget before checking which parameter is still poorly constrained.

# Removed lessons (not shown to the agent)

- [id 1, removed after m043] Do not assume knockdowns are the best lever. Judge each intervention by how much the parameter error drops after refitting. If several knockdowns leave the error flat, switch to a 5x raise of a species not yet raised, since raises can reach saturation constants that knockdowns miss. (why: Knockdowns of Rho, Z and Y did not reduce parameter error (0.611 -> 0.566 -> 0.561 -> 0.572). The big drop (0.567 -> 0.226) came from a 5x raise of Y in the final run, so knockdowns were not clearly the best value here.)
