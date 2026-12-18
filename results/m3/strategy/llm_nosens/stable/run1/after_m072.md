# Lessons (read by the planner and executor, best first)

- [id 2, score 3] Do not treat a small max_relative_change between fits as proof of convergence. Refit after every run and track parameter error or prediction error on held-out interventions, not only the fit change.
- [id 3, score 2] Spread the budget over about 5-6 distinct interventions (baseline, each species raised, each species knocked down) with 6-8 points each. Keep a final run of about 9 points for whichever intervention is most promising, rather than always capping at 8.
- [id 4, score 2] A baseline run with no intervention can worsen the fit (parameter error rose from 0.344 to 0.611 after the first run), since it constrains only some parameters. Do not spend a large share of the budget on the baseline alone. Pair it early with a raised-amount run.
- [id 5, score 1] Raise each species not yet raised at least once, and also knock down the species that feeds a binding or complex-forming step to about 0.1x. In this run the RL knockdown produced the largest single gain (parameter error 0.565 to 0.112), more than any raise.
- [id 6, score 1] Keep a reserve of about 20-25 for a final run aimed at the parameter that is still poorly constrained after the last refit. Name that parameter explicitly, then choose the intervention that isolates it.
- [id 7, score 1] Cost per run appears to be about 2 per measured point plus 5 (7 points = 19, 6 points = 17, 8 points = 21). Use this to plan the exact number of points that fits the remaining budget.
- [id 8, score 1] Knockdowns (to about 0.1x) of species that feed a binding or complex-forming step are high-value and often reveal parameters that raises cannot. Include at least one knockdown per such species in the plan.
- [id 9, score 1] Plan the budget so the final two or three runs are chosen after a refit, each aimed at a specific parameter still flagged as uncertain. Do not fill the remaining budget with coverage runs for species that have already been tested.

# Removed lessons (not shown to the agent)

- [id 1, removed after m043] Do not assume knockdowns are the best lever. Judge each intervention by how much the parameter error drops after refitting. If several knockdowns leave the error flat, switch to a 5x raise of a species not yet raised, since raises can reach saturation constants that knockdowns miss. (why: Knockdowns of Rho, Z and Y did not reduce parameter error (0.611 -> 0.566 -> 0.561 -> 0.572). The big drop (0.567 -> 0.226) came from a 5x raise of Y in the final run, so knockdowns were not clearly the best value here.)
