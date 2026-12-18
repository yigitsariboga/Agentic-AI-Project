# Lessons (read by the planner and executor, best first)

- [id 2, score 5] Use early spacing for fast transients (first ~10 time units) and even spacing for slow or late behavior. Keep about 10 points per two-species run, measuring every measurable species.
- [id 3, score 4] Track the per-step parameter error and the fit's max relative change after each run. When successive runs stop reducing them substantially (about 3-4 diverse interventions here), use a remaining run at a different intervention level as a nonlinearity check.
- [id 1, score 3] Start with one baseline run at reference amounts, then add interventions that each excite a different pathway. Raise and knock down measured species (about 10x or 0.1x) early, since they give large, measurable responses. Hidden-species interventions gave smaller gains in the runs so far, so try them after the measured-species interventions.
- [id 5, score 3] Keep a per-run record of parameter error and max relative change. Stop buying only when the error and max relative change have plateaued across several runs. Choose the final run from the least-explored species or pathway, but check that it is likely to help before buying.
- [id 6, score 3] Plan about six runs of equal cost and spend the full budget unless the error has fully plateaued. Late runs may give little gain.
- [id 7, score 3] A knockdown or raise can temporarily worsen the fit because it exposes structural misfit. Do not judge an intervention by one step; check whether later runs recover the error.
- [id 8, score 2] Interventions that move a measured species into a new regime (a 10x raise into saturation or a 0.1x knockdown) gave large single-step error drops. Prioritize these when saturation constants are uncertain.
- [id 11, score 2] Keep spending the full budget while per-run error is still falling sharply. Stopping early risks leaving parameters unresolved, as the last runs here still cut error by about half.
- [id 12, score 2] For each measured species, try both a raise (about 10x) and a knockdown (about 0.1x) so that both sides of saturation and the low-level regime are constrained.
- [id 9, score 1] Max relative change near 0.001 after a run means the fit has converged, not that parameters are accurate. Use the remaining budget on a new intervention type to test identifiability, not on repeats of the same type.
- [id 13, score 1] Prediction error on new experiments can drop to near zero while parameter error stays around 0.07. Judge progress by parameter error where the true values are known, not by the prediction fit alone.
- [id 14, score 1] When a late run worsens the parameter error, consider a different intervention type next time instead of repeating a similar one, since the last-run choice did not improve the fit here.
- [id 15, score 1] Use measured-species interventions first, since they gave the largest early drops. Save hidden-species interventions for later runs, and expect them to add smaller gains.

# Removed lessons (not shown to the agent)

- [id 4, removed after m043] Do not assume raising an input or upstream species is high-value. Judge candidates by how much the predicted measured response changes, and prefer interventions on measured species that drive saturable terms. (why: Raising the input species Rho 10x reduced error only from 0.396 to 0.386, far less than raising measured species (Y 10x dropped error to 0.179). The advice to prioritize unperturbed inputs misled the choice.)
- [id 10, removed after m072] Make sure every species class (measured and unmeasured) has been perturbed at least once before the budget ends. Expect hidden-species perturbations to give smaller gains than measured-species ones. (why: Perturbing the hidden species Gd gave only a small gain, and the 'big late drop' claim did not hold. Perturbing every class is still reasonable, but it should not be expected to give large gains.)
