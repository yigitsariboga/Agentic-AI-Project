# Lessons (read by the planner and executor, best first)

- [id 1, score 5] Start with a strong intervention (a large, about 10x, raise of a measured species) rather than a plain unperturbed run. Unperturbed runs rarely move parameters that the default trajectory does not excite.
- [id 2, score 5] Spend budget on distinct interventions, each targeting a different species (raise or knock down measured species, and raise or knock down hidden ones). Hidden-species interventions are the only way to constrain their feedback parameters. Avoid repeating the same perturbation.
- [id 3, score 4] Choose each next run from the refit: check per-step error and the widest-uncertainty parameters first. When the error stops moving after a run (changes under about 0.01), further runs of the same type add little; switch species or stop buying.
- [id 4, score 2] Prefer large raises of species first. Use knockdowns only for species whose parameters are still uncertain, since knockdowns of fitted species gave little gain.
- [id 6, score 2] Before buying, check that a planned intervention actually targets a parameter that is still uncertain. Keep at least one run in reserve for the last poorly constrained parameter, rather than spreading budget evenly over every species.
- [id 7, score 2] Early fits on few runs can get worse, not better (error rose from 0.412 to 0.517 after the first run). Do not judge a run by the first refit alone; compare error after several runs.
- [id 8, score 2] Watch the fit diagnostics for blow-ups: a max relative parameter change in the thousands (e.g. 2500x or 2700x) signals a poorly identified parameter being pushed around. Respond with a targeted run on that parameter's species, not by trusting the jump.
- [id 10, score 2] Raise each hidden species once (within the budget) as an early run: a hidden-species raise can expose feedback parameters that measured-species interventions cannot reach, and it gave the largest drop after the first raise.
- [id 11, score 2] Measure every observable species at every run, with dense early times, so each intervention is informative about all coupled parameters.
- [id 5, score 1] Do not commit to a fixed multi-run plan up front. The plan was written for all six runs before any data, which limits adaptivity. Buy one or two runs, refit, and then pick the next intervention by which parameter is still widest.
- [id 9, score 1] Use each run to predict the next one: the prediction error on new experiments fell from 0.474 to 0.01, so a run whose predictions already match the data adds little, and a run that misses them is the most informative choice for what to buy next.
- [id 13, score 1] Do not treat knockdowns as low-value. When the widest-uncertainty parameter sits in a saturating reaction, a knockdown (e.g. to 0.1x) of its input species can move the parameter off saturation and produce the largest error drop, so include one knockdown among the late runs.
- [id 14, score 1] Use the refit error as the stop signal: keep buying while the error still drops by more than about 0.05 per run. Only stop or reserve budget when several consecutive refits change by less than about 0.01.
- [id 15, score 1] Cover every hidden species with one strong raise early, then spend the remaining runs on the widest parameter, alternating between a raise and a knockdown of the species that feeds it. Keep the last run for the most uncertain parameter after the final refit.

# Removed lessons (not shown to the agent)

- [id 12, removed after m084] Budget tip: if the first two or three runs cover all species and the error is near its floor, reserve the remaining budget rather than spending it on repeat knockdowns; a run that adds little can be skipped. (why: The error was far from its floor after three runs (0.233) and the last knockdown gave the biggest gain. Reserving budget on the basis of this tip would have skipped the most useful run.)
