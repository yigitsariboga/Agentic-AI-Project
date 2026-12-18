# Lessons (read by the planner and executor, best first)

- [id 2, score 6] Include at least one intervention on a hidden (unmeasured) species. Its effect shows up only through measured species, and it was the main handle on the parameters that were otherwise unidentifiable.
- [id 1, score 5] Do not rely on a plain baseline run alone. Perturbation experiments (raising a species 10x or knocking it down to about 0.1x) expose parameters the reference trajectory cannot. Check parameter error after each run: a perturbation can also destabilise the fit, so keep it only if the refit stays consistent.
- [id 3, score 5] Before each run, refit all parameters and use a sensitivity or uncertainty estimate to rank candidate interventions. Treat the predicted gain as a guess: verify it against the refit afterward, and if a run worsens the fit, do not repeat that kind of intervention. Keep about 10 points per measured species per run and mix early and even spacing.
- [id 5, score 5] Prefer knockdowns of hidden species that feed measured ones over large raises of measured species. In this run, the hidden-species knockdown gave the biggest improvement while the 10x raises of measured species mostly increased error.
- [id 6, score 4] Reserve budget for verification: if the final planned run is predicted to help but the fit after it degrades, the last spend is wasted. Consider a smaller final run or a repeat of the best earlier intervention instead of a new one.
- [id 8, score 4] Chi2 per point near 0.7-0.8 with about 10% noise means the model fits within noise. Use it as a sanity check, not as a trigger for extra refits, unless it rises well above 1.
- [id 7, score 3] Once parameter error is already small (here about 0.03 after the first two or three perturbations), later runs bring only marginal gains. Spend the last run on a verification or a repeat of the best intervention rather than a new type.
- [id 10, score 3] Track parameter error (or a proxy such as refit spread) after every run and report the best fit seen, not the last one. Late runs can nudge the estimate away from the truth once error is already near 0.01.
- [id 12, score 3] Use early-spaced time points for knockdown runs, where the fast transient is informative, and even spacing for raises. Keep the total runs to about 10 points per measured species.
- [id 9, score 2] Start with one baseline run to anchor the fit. Then try knockdowns of hidden species that feed measured outputs, but expect that some will not help; judge each by the refit error, not by the predicted gain.
- [id 13, score 2] Rank candidate knockdowns by the refit error reduction you actually observe, not only by predicted a-optimal scores. In this run the top-ranked knockdowns of two hidden species raised error, while lower-ranked ones lowered it.
- [id 4, score 1] Watch the fit quality after each run. A chi2 per point well above 1 (here 4 to 9) signals model misfit or a stuck optimizer, so refit from several starting points before choosing the next experiment.
- [id 14, score 1] If an intervention on a hidden species does not reduce parameter error, move on to a different hidden species rather than repeating or raising the same one. Hidden-species knockdowns that sit next to saturating (Km-type) terms were the most informative here.
- [id 15, score 1] When every run is an intervention, keep one budget slot for a repeat of the best-performing intervention only if the last run's refit worsened error. If the final run improved error, spend the whole budget on new information.

# Removed lessons (not shown to the agent)

- [id 11, removed after m184] Pair a knockdown and a moderate raise of the same hidden species that feeds measured outputs. Together they constrain its production and decay terms better than either alone. (why: The paired knockdown-plus-raise on Z did not help. The 5x and 3x raises of Z both increased error after the Z knockdown had already helped.)
