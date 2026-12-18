# Lessons (read by the planner and executor, best first)

- [id 1, score 1] Do not rely on a plain baseline run alone. Perturbation experiments (raising a species 10x or knocking it down to about 0.1x) exposed parameters that the reference trajectory could not, and parameter error dropped from about 0.40 to 0.05 over six runs.
- [id 2, score 1] Include at least one intervention on a hidden (unmeasured) species. Its effect shows up only through measured species, and it was the main handle on the parameters that were otherwise unidentifiable.
- [id 3, score 1] Before each run, refit all parameters and use a sensitivity or uncertainty estimate to pick the next intervention. Choose the one that most reduces predicted uncertainty, and spend the full budget with 10 points per measured species per run. Early-spaced and evenly spaced sampling were both useful, so mix them rather than fixing one.
