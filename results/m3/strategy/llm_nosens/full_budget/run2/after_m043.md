# Lessons (read by the planner and executor, best first)

- [id 1, score 3] Start with one baseline run at reference amounts, then add interventions that each excite a different pathway. Raise measured species and knock down measured species (about 10x or 0.1x) first, since they produce large, measurable responses. Raising an unmeasured species is worth one try but may add little. Each intervention should target the parameters the previous fit left most uncertain.
- [id 2, score 3] Use early spacing for fast transients (first ~10 time units) and even spacing for slow or late behavior. Keep about 10 points per two-species run, measuring every measurable species.
- [id 3, score 2] Track the per-step parameter error and the fit's max relative change after each run. When successive runs stop reducing them substantially (about 3-4 diverse interventions here), use a remaining run at a different intervention level as a nonlinearity check.
- [id 5, score 1] Keep a per-run record of parameter error and max relative change. Stop buying only when the error and max relative change have plateaued across several runs. Reserve the final run for the least-explored species or pathway.
- [id 6, score 1] Plan about six runs of equal cost and spend the full budget unless the error has fully plateaued. Late runs may give little gain.
- [id 7, score 1] A knockdown of a measured species can temporarily worsen the fit (error rose from 0.386 to 0.483) because it exposes structural misfit. Do not judge an intervention by one step; check whether later runs recover the error.
- [id 8, score 1] Interventions that raise a measured species into a saturable regime gave the largest single error drop here (0.386 to 0.179). Prioritize these when the fit has large uncertainty in saturation constants.
- [id 9, score 1] Max relative change near 0.001 after a run means the fit has converged, not that parameters are accurate. Use the remaining budget on a new intervention type to test identifiability, not on repeats of the same type.

# Removed lessons (not shown to the agent)

- [id 4, removed after m043] Do not assume raising an input or upstream species is high-value. Judge candidates by how much the predicted measured response changes, and prefer interventions on measured species that drive saturable terms. (why: Raising the input species Rho 10x reduced error only from 0.396 to 0.386, far less than raising measured species (Y 10x dropped error to 0.179). The advice to prioritize unperturbed inputs misled the choice.)
