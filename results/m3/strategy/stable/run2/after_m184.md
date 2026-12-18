# Lessons (read by the planner and executor, best first)

- [id 1, score 4] Raise or knock down starting amounts (about 10x up, or near zero for knockdown) of the species that drive the unidentified parameters. Plain default-start runs often leave rate constants flat and unidentifiable, while these interventions moved parameter error the most.
- [id 2, score 4] Refit after every experiment and pick the next intervention from the parameter with the largest remaining relative uncertainty or the largest predicted drop in a sensitivity-based score. Stop early only when refits no longer move the estimates and the score is low; otherwise spend the budget.
- [id 3, score 4] Use about 8 points per run and cost-efficient settings: early-weighted spacing for fast transients, even spacing for slow trends. Measure only the species that the target parameter affects when possible, because each measured value adds cost.
- [id 5, score 3] Before running, compute cost per run (points x measured species) and divide the budget to get the number of runs; plan a sequence only loosely and let the refit ranking choose each intervention.
- [id 8, score 2] Prefer raising the species that feeds the most reactions first: in this run the species with the broadest downstream role gave the largest error drop, while raising a species with only one or two reactions added little.
- [id 6, score 1] Measuring all observable species in every run cost no extra per species beyond the per-point cost here, and it let each refit constrain several downstream steps at once.
- [id 7, score 1] When error stops changing across two or three consecutive refits, spend one more run on a new intervention type (a different species raised) as a prediction check before stopping; a flat fit can hide a parameter that no run has yet excited.
- [id 9, score 1] Treat the planned run count as a ceiling, not a target: the run stopped at 5 of 7 planned runs once estimates were stable, which saved budget and avoided pointless runs.
- [id 10, score 1] A single refit can get worse after a run (error rose from 0.203 to 0.273 after one raise). Do not stop or drop an intervention type on one bad refit; check whether the next run of a different type recovers it.
- [id 11, score 1] Alternate intervention types across runs (raise one species, knock another down, raise a third) rather than repeating the same type. Mixing types excited different parameters and gave the largest combined error drop.
- [id 12, score 1] Measuring two species doubles run cost at fixed points per run. When budget is tight, measure only the species whose values the next intervention is meant to constrain.

# Removed lessons (not shown to the agent)

- [id 4, removed after m184] Knocking a species down to near zero gave a smaller error gain than raising it 10x in this run, so prefer raising starting amounts first and use knockdowns mainly to isolate a step that a raise cannot separate. (why: Knocking X down to near zero cut error from 0.273 to 0.152, a larger gain than some raises. The claim that raises always beat knockdowns did not hold in this run.)
