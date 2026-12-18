# Lessons (read by the planner and executor, best first)

- [id 1, score 1] Start the first experiment from the reference (non-zero) initial amounts rather than zeros, so the dynamics excite most rate parameters in a single run.
- [id 2, score 1] Compare sampling schedules cheaply: a dense-early time grid often sharpens fast initial rates more than another even-spaced run, so try one early-dense run after a baseline before buying interventions.
- [id 3, score 1] Use single-species interventions (knockdown to about 0.1x or elevation to about 3-5x) on species that a plain run cannot separate; refit after each one and stop once parameter error and prediction error stop changing, since saving budget is allowed when the fit is stable.
