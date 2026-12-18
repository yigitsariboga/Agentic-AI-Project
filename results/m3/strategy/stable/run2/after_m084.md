# Lessons (read by the planner and executor, best first)

- [id 1, score 2] Raise or knock down starting amounts (about 10x up, or near zero for knockdown) of the species that drive the unidentified parameters. Plain default-start runs often leave rate constants flat and unidentifiable, while these interventions moved parameter error the most.
- [id 2, score 2] Refit after every experiment and pick the next intervention from the parameter with the largest remaining relative uncertainty or the largest predicted drop in a sensitivity-based score. Stop early only when refits no longer move the estimates and the score is low; otherwise spend the budget.
- [id 3, score 2] Use about 8 points per run and cost-efficient settings: early-weighted spacing for fast transients, even spacing for slow trends. Measure only the species that the target parameter affects when possible, because each measured value adds cost.
- [id 4, score 1] Knocking a species down to near zero gave a smaller error gain than raising it 10x in this run, so prefer raising starting amounts first and use knockdowns mainly to isolate a step that a raise cannot separate.
- [id 5, score 1] Before running, compute cost per run (points x measured species) and divide the budget to get the number of runs; plan a sequence only loosely and let the refit ranking choose each intervention.
- [id 6, score 1] Measuring all observable species in every run cost no extra per species beyond the per-point cost here, and it let each refit constrain several downstream steps at once.
