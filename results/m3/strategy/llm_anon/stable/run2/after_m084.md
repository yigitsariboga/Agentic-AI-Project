# Lessons (read by the planner and executor, best first)

- [id 1, score 2] Start the first experiment from the reference (non-zero) initial amounts rather than zeros, so the dynamics excite most rate parameters in a single run.
- [id 2, score 2] Compare sampling schedules cheaply: a dense-early time grid often sharpens fast initial rates more than another even-spaced run, so try one early-dense run after a baseline before buying interventions.
- [id 3, score 1] Use single-species interventions on hidden species (elevate to about 3-5x or knock down to about 0.1x) when a plain run cannot separate parameters. After each one, refit and check that parameter error actually dropped; a predicted sensitivity gain can fail to materialize. Stop when parameter error and prediction error stop changing.
- [id 4, score 1] Rank candidate interventions by a sensitivity score, but verify each one after refitting: a knockdown that was predicted to help can leave parameter error flat or slightly worse, so do not assume every planned run is worth its cost.
- [id 5, score 1] Elevating an upstream hidden species (about 5x initial amount) with early-dense sampling was the single most informative run; try this type of intervention before knockdowns when parameters governing early dynamics are poorly determined.
- [id 6, score 1] Do not spend the whole budget on a fixed plan of small runs by default; if the last refit still shows large changes in parameter estimates, one more informative run is worth it, but if the fit has stabilized, keep the remainder.
