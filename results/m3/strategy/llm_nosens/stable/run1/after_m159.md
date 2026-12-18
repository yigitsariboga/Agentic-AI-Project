# Lessons (read by the planner and executor, best first)

- [id 2, score 4] Do not treat a small max_relative_change between fits as proof of convergence. Refit after every run and track parameter error or prediction error on held-out interventions, not only the fit change.
- [id 3, score 2] Spread the budget over about 5-6 distinct interventions (baseline, each species raised, each species knocked down) with 6-8 points each. Keep a final run of about 9 points for whichever intervention is most promising, rather than always capping at 8.
- [id 5, score 2] Raise each species not yet raised at least once, and knock down each species that feeds a production or binding step to about 0.1x. Knockdowns of upstream feeders often isolate parameters that raises cannot.
- [id 7, score 2] Cost per run appears to be about 2 per measured point plus 5 (7 points = 19, 6 points = 17, 8 points = 21). Use this to plan the exact number of points that fits the remaining budget.
- [id 8, score 2] Knockdowns (to about 0.1x) of species that feed a binding or complex-forming step are high-value and often reveal parameters that raises cannot. Include at least one knockdown per such species in the plan.
- [id 9, score 2] Plan the budget so the final two or three runs are chosen after a refit, each aimed at a specific parameter still flagged as uncertain. Do not fill the remaining budget with coverage runs for species that have already been tested.
- [id 4, score 1] A baseline run with no intervention is a useful anchor but alone may not pin down every parameter, so pair it early with an intervention run. Its effect on fit error varies by model; judge it by the refit, not in advance.
- [id 6, score 1] Keep a reserve of about 20-25 for a final run aimed at the parameter that is still poorly constrained after the last refit. Name that parameter explicitly, then choose the intervention that isolates it.
- [id 10, score 1] Stop once refit parameter error and held-out prediction error on new interventions are both low, even if budget remains. Spending the rest adds little when predictions already match, and this run finished at 84 of 150 with error 0.012.
- [id 11, score 1] Use early spacing for raises and knockdowns that change fast dynamics, and even spacing for baseline and slow-decay checks. Early spacing gave informative fits for the perturbed runs here.
- [id 12, score 1] When a species appears in both a production term and a decay or self-loss term, a knockdown and a raise of that species together separate the two effects better than a single run.

# Removed lessons (not shown to the agent)

- [id 1, removed after m043] Do not assume knockdowns are the best lever. Judge each intervention by how much the parameter error drops after refitting. If several knockdowns leave the error flat, switch to a 5x raise of a species not yet raised, since raises can reach saturation constants that knockdowns miss. (why: Knockdowns of Rho, Z and Y did not reduce parameter error (0.611 -> 0.566 -> 0.561 -> 0.572). The big drop (0.567 -> 0.226) came from a 5x raise of Y in the final run, so knockdowns were not clearly the best value here.)
