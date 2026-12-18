# Lessons (read by the planner and executor, best first)

- [id 1, score 4] Open with one baseline run at reference starting amounts, measuring two species with even time spacing, so the fit has a common anchor before any intervention is chosen.
- [id 2, score 4] Spend the rest of the budget on interventions that change the system: knock each species down (to about 0.1) and raise each key starting amount 10x. Each intervention isolates that species' own decay and the production it drives, which a plain run mixes together. This works even for hidden species.
- [id 3, score 4] Refit after every run and let the largest remaining confidence interval pick the next experiment. Use early time spacing for fast responses (knockdowns, decay) and even spacing for slower or saturating behavior. With a tight budget, keep a fixed run format (for example 10 points x 2 species) so the final run can be bought exactly.
- [id 4, score 3] Rank candidate interventions by a predicted sensitivity or optimal-design score before buying them; in practice this tracked realized error reduction reasonably well.
- [id 5, score 3] A run that temporarily raises the fit's max relative change or chi2 can still be valuable. Judge each experiment by how much it shrinks the widest remaining confidence intervals, not by whether the fit looks smoother.
- [id 6, score 3] Measure every observable species in every run when the per-point cost is the same. The extra species add constraints at no extra budget, and the cost stays predictable for the final purchase.
- [id 9, score 2] Hidden species are constrained only indirectly, through the measured species they feed. Choose interventions that move the measured outputs strongly, so that hidden-state parameters are pinned by their effect on visible species.
- [id 7, score 1] Do not repeat the same intervention on the same species back to back. The second raise of one species gave a much smaller gain than the first, so after one intervention on a species, prefer a different species or a knockdown until the remaining score gains are compared.
- [id 10, score 1] Prefer knockdowns of measured species (to about 0.1) with early spacing as the first interventions. In this run they gave larger error drops than 10x raises, because they isolate each species' own decay.
- [id 11, score 1] A large starting-amount raise can push max relative change very high and still fail to help. Before spending more budget on that species, check whether its knockdown is predicted to be more informative.
- [id 12, score 1] Keep the per-run cost fixed and plan the budget so the final run is affordable. Reserve the last purchase for the candidate with the lowest predicted design score after a refit, even if it is a small targeted knockdown.

# Removed lessons (not shown to the agent)

- [id 8, removed after m184] Expect the largest error drop from the first one or two interventions that touch many parameters at once (a 10x raise of a central starting amount). Spend the early budget there and leave small, targeted knockdowns for the end. (why: The largest early drop did not come from a 10x raise of a central amount. The Y raise was the first intervention and increased error, while the Y knockdown gave the largest drop. Early budget on a big raise is not guaranteed to pay off.)
