# Lessons (read by the planner and executor, best first)

- [id 2, score 5] Do not treat a small max_relative_change between fits as proof of convergence. Refit after every run and track parameter error or prediction error on held-out interventions, not only the fit change.
- [id 3, score 3] Spread the budget over about 5-6 distinct interventions (baseline, each species raised, each species knocked down) with 6-8 points each. Keep a final run of about 9 points for whichever intervention is most promising, rather than always capping at 8.
- [id 5, score 3] Raise each species not yet raised at least once, and knock down each species that feeds a production or binding step to about 0.1x. Knockdowns of upstream feeders often isolate parameters that raises cannot.
- [id 8, score 3] Knockdowns (to about 0.1x) of species that feed a binding or complex-forming step are high-value and often reveal parameters that raises cannot. Include at least one knockdown per such species in the plan.
- [id 4, score 2] A baseline run with no intervention is a useful anchor but alone may not pin down every parameter, so pair it early with an intervention run. Its effect on fit error varies by model; judge it by the refit, not in advance.
- [id 9, score 2] Plan the budget so the final two or three runs are chosen after a refit, each aimed at a specific parameter still flagged as uncertain. Do not fill the remaining budget with coverage runs for species that have already been tested.
- [id 11, score 2] Use early spacing for raises and knockdowns that change fast dynamics, and even spacing for baseline and slow-decay checks. Early spacing gave informative fits for the perturbed runs here.
- [id 6, score 1] Keep a reserve of about 20-25 for a final run aimed at the parameter that is still poorly constrained after the last refit. Name that parameter explicitly, then choose the intervention that isolates it.
- [id 7, score 1] Cost per run is 5 plus (number of measured species) per point (here 3 species: 10 points = 35, 8 points = 29). Confirm from the first run's cost before planning the exact point count for the remaining budget.
- [id 10, score 1] Stop once refit parameter error and held-out prediction error on new interventions are both low, even if budget remains. Spending the rest adds little when predictions already match, and this run finished at 84 of 150 with error 0.012.
- [id 12, score 1] When a species appears in both a production term and a decay or self-loss term, a knockdown and a raise of that species together separate the two effects better than a single run.
- [id 13, score 1] Starting amounts matter: if a species starts at zero, raising it does nothing, so use a knockdown of its upstream feeder or raise a species that starts above zero instead.
- [id 14, score 1] Parameter error often drops most on the first perturbation of each new species and then plateaus; when about 3 parameters remain uncertain near the end, choose the last run to target one of them by name.
- [id 15, score 1] Using nearly all the budget was fine here (parameter error 0.08, prediction error 0.013), but reserve roughly 20-25 for a post-refit targeted run so that the final choice can respond to what the last fit still leaves uncertain.

# Removed lessons (not shown to the agent)

- [id 1, removed after m043] Do not assume knockdowns are the best lever. Judge each intervention by how much the parameter error drops after refitting. If several knockdowns leave the error flat, switch to a 5x raise of a species not yet raised, since raises can reach saturation constants that knockdowns miss. (why: Knockdowns of Rho, Z and Y did not reduce parameter error (0.611 -> 0.566 -> 0.561 -> 0.572). The big drop (0.567 -> 0.226) came from a 5x raise of Y in the final run, so knockdowns were not clearly the best value here.)
