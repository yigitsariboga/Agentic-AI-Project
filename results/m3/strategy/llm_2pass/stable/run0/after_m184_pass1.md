# Lessons (read by the planner and executor, best first)

- [id 1, score 3] Start with a baseline run at default amounts (measure all observable species, about 10 points, early spacing) to get a first fit and check the scale of each species.
- [id 2, score 3] Follow the baseline with intervention runs that knock down or raise each species in turn (including hidden ones, via their starting amounts). Each perturbation exposes different rate terms that a plain run cannot separate, and this reduced parameter error from about 0.3 to about 0.01 in four runs.
- [id 3, score 2] Refit after every run. Stop when the well-identified estimates stop moving, judging by parameters whose uncertainty is already small; a few poorly identified parameters with large relative changes should not block stopping. Do not buy runs just to spend the budget.
- [id 4, score 2] Rank candidate interventions by an expected-information or A-optimal score computed from the current fit, and target the least-identified parameter. Knocking down the species that feeds that parameter's rate gave the biggest gain in this run (error 0.435 to 0.063).
- [id 6, score 2] Plan the budget as a baseline plus about four to six targeted perturbations at 10 points each. Keep a reserve only if the last run's gain is uncertain, and check after each run whether the most uncertain parameter's uncertainty dropped.
- [id 7, score 1] A low chi2 per point does not mean parameters are identified. In this run chi2 stayed near 0.6-0.8 while parameter error still moved a lot, so judge progress by parameter uncertainty and the A-optimal score, not by fit quality alone.
- [id 8, score 1] Do not stop just because the max relative change of the last refit looks small. The final raise of an observed species to 10x gave the biggest late improvement, so keep buying targeted runs while the top-ranked score is still large relative to the others.
- [id 9, score 1] Early in the budget, knocking down a species to 0.1x and raising a hidden species to 10x were both useful for exposing rate terms that a plain run could not separate. Use them as the first perturbations after the baseline.

# Removed lessons (not shown to the agent)

- [id 5, removed after m184] Rank interventions by expected information, not by whether the species is hidden. Hidden upstream knockdowns and raises of observed species can both give large gains, so compare their scores directly. (why: The hidden-species preference was only partly supported. The Z knockdown helped, but the final raise of observed Y to 10x gave the largest late gain (0.185 to 0.032). Species type should not override the score ranking.)
