# Lessons (read by the planner and executor, best first)

- [id 1, score 1] Do not rely on plain baseline trajectories alone. Interventions that change the starting amount of a species (raise it about 10x or knock it down to about 0.1x) expose parameters that a reference run cannot separate, and they reduced parameter error far more per unit cost in this run.
- [id 2, score 1] Before each purchase, compare candidate interventions by how much they shrink the predicted uncertainty of the least-identified parameters, and re-fit after every run. Let the next experiment target whichever parameter is still least certain, rather than following a fixed plan.
- [id 3, score 1] Use early-weighted or dense time spacing for runs that probe fast transients, and cover each measured species in every run. Two-species measurements at about 10 points cost 25 here and gave steady gains; a run can be shortened to save budget once the fit stops changing.
