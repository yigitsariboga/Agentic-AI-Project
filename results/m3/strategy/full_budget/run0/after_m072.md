# Lessons (read by the planner and executor, best first)

- [id 1, score 2] Do not rely on a single unperturbed baseline run. A baseline fit alone can be unstable (parameters shifted by several-fold between fits), so the next experiment should be an intervention that changes the system.
- [id 3, score 2] After the basic structure is identified, vary starting amounts of each species at high (about 5-10x) and low (about 0.1-0.2x) levels, with time spacing matched to the fast transient. Expect diminishing returns after about three interventions, and judge each new run by the refit change in parameter error.
- [id 4, score 1] Raising the abundant upstream input or receptor-like species by 10x gave the largest realized improvement in parameter error, because it increases the flux through the reactions that are poorly constrained. Prefer such raises when the goal is to pin binding or production rates.
- [id 5, score 1] Predicted optimal-design scores were poor guides to realized gains. Run the cheapest informative intervention, refit, and check whether parameter error actually fell before committing more budget.
- [id 6, score 1] Spend the budget early and keep a reserve only if the fit is still unstable. Late, small-gain runs (such as a final knockdown of a hidden species) rarely justify their cost once prediction error is already low.

# Removed lessons (not shown to the agent)

- [id 2, removed after m072] Do not assume a source-species knockdown is the best test. Choose interventions by the realized drop in parameter error after refitting, not by a predicted design score. A knockdown can temporarily make the fit worse. (why: The G knockdown was the first experiment and raised parameter error from 0.44 to 0.54. The largest realized drop came from raising R 10x (0.54 to 0.20), and Gd knockdown also helped more. Knockdown of a source species was not reliably the best first test.)
