# Lessons (read by the planner and executor, best first)

- [id 1, score 1] Knockdowns (setting a species to about 0.1x its reference start) gave the largest accuracy gains per unit cost in this run, more than raising amounts 5x or 10x. Prefer knocking down each controllable species, including hidden ones, early in the budget.
- [id 2, score 1] Do not treat a small max_relative_change between fits as proof of convergence. In this run the parameter error rose on the final 12-point, 10x run even though the fit change shrank. Keep a few diverse interventions and check whether new data shifts the fit, rather than piling more points onto one perturbation.
- [id 3, score 1] Spread the budget over about 5-6 distinct interventions (baseline, each species raised, each species knocked down) with 6-8 points each, instead of one large final run. Each run costs 5 plus 1 per measured value, so a 6-point run is cheap; reserve only a small remainder for a follow-up on the least constrained axis.
