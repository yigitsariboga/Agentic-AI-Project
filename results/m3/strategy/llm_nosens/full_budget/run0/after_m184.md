# Lessons (read by the planner and executor, best first)

- [id 1, score 3] Run one baseline experiment from the reference state first, then expect its refit to be poorly identified (large relative jumps in some couplings). Use it only to set time scales, not as the main source of parameter estimates.
- [id 2, score 3] Design interventions that isolate one term at a time: raise a single species by about 5-10x, or knock a species down toward 0.1x, so that its production and decay terms dominate the measured trajectory. Judge each intervention by how much it moves the parameter error, not by a fixed rule about which species to hit first.
- [id 3, score 3] Measure every species you can afford at each run (the marginal cost is small), and refit after each experiment. Stop once refit changes fall well below the noise level or the parameter error stops improving; spend a late, cheap check on whichever coupling still moves most, using even spacing so late-time plateaus are covered.
- [id 4, score 1] Before planning raises, check which species start at zero by default. Raising a zero-start species does nothing, so intervene on species with nonzero starting amounts, or knock down a reactant to test its association term.
- [id 6, score 1] Once error drops to about 0.05 or below and refits barely move, spend leftover budget on a few cheap late-time checks of the least-constrained coupling, rather than running more full-size interventions.
- [id 7, score 1] Prefer raising a species that has a nonzero starting amount to 5-10x as the early intervention. In this run the raises cut error more than the knockdowns did, and they also gave the largest relative changes to the fit.
- [id 8, score 1] After each refit, check which intervention most reduced error and which parameter still moves most. Target the next experiment at the species tied to that parameter, not at a fixed plan order. Probing the last species (here Z) only at the end left its couplings weakly constrained.
- [id 9, score 1] Do not spend an early run on a knockdown that barely changes the trajectories. If a planned experiment leaves error essentially unchanged after refit, switch to a different species or a raise rather than finishing the planned sequence.

# Removed lessons (not shown to the agent)

- [id 5, removed after m184] Knocking down an upstream reactant to about 0.1x was the single most informative early intervention. It slowed production of a downstream complex and exposed the association rate that the baseline barely constrained. (why: The reactant knockdown was not the most informative early intervention here. The Y knockdown left error essentially unchanged, while the X raise and the later Y raise were much more useful. Do not assume a knockdown is the best first move.)
