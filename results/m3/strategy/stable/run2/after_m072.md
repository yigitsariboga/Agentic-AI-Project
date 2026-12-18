# Lessons (read by the planner and executor, best first)

- [id 1, score 5] Raise or knock down starting amounts (about 10x up, or near zero for knockdown) of the species that drive the unidentified parameters. Plain default-start runs often leave rate constants flat and unidentifiable, while these interventions moved parameter error the most.
- [id 2, score 5] Refit after every experiment and pick the next intervention from the parameter with the largest remaining relative uncertainty or the largest predicted drop in a sensitivity-based score. Stop early only when refits no longer move the estimates and the score is low; otherwise spend the budget.
- [id 3, score 5] Use about 8 points per run and cost-efficient settings: early-weighted spacing for fast transients, even spacing for slow trends. Measure only the species that the target parameter affects when possible, because each measured value adds cost.
- [id 5, score 4] Before running, compute cost per run (points x measured species) and divide the budget to get the number of runs; plan a sequence only loosely and let the refit ranking choose each intervention.
- [id 8, score 2] Prefer raising the species that feeds the most reactions first: in this run the species with the broadest downstream role gave the largest error drop, while raising a species with only one or two reactions added little.
- [id 10, score 2] A single refit can get worse after a run (error rose from 0.203 to 0.273 after one raise). Do not stop or drop an intervention type on one bad refit; check whether the next run of a different type recovers it.
- [id 11, score 2] Alternate intervention types across runs (raise one species, knock another down, raise a third) rather than repeating the same type. Mixing types excited different parameters and gave the largest combined error drop.
- [id 7, score 1] When error stops changing across two or three consecutive refits, spend one more run on a new intervention type (a different species raised) as a prediction check before stopping; a flat fit can hide a parameter that no run has yet excited.
- [id 9, score 1] Treat the planned run count as a ceiling. Stop early only if estimates stop moving; if error is still falling near the end, spend the remaining budget.
- [id 12, score 1] Each measured species doubles cost at fixed points per run. When budget is tight, measure only the species the next intervention is meant to constrain.
- [id 13, score 1] Large starting-amount changes (about 10x) can blow up the fit: relative changes reached several thousand after one raise. Refit after each run and check that the estimates stay sane before trusting them.
- [id 14, score 1] A final run as a prediction check on a new intervention type cut prediction error for new experiments from about 0.52 to 0.01. Reserve budget for one such check before stopping.

# Removed lessons (not shown to the agent)

- [id 4, removed after m184] Knocking a species down to near zero gave a smaller error gain than raising it 10x in this run, so prefer raising starting amounts first and use knockdowns mainly to isolate a step that a raise cannot separate. (why: Knocking X down to near zero cut error from 0.273 to 0.152, a larger gain than some raises. The claim that raises always beat knockdowns did not hold in this run.)
- [id 6, removed after m072] Measuring all observable species in every run adds cost per species, so weigh each extra measured species against the budget. (why: Measuring two species did cost extra: each run cost 21 for 8 points x 2 species. This lesson is wrong about per-species cost and is folded into lesson 12.)
