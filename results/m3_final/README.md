# M3 final results (561 runs, finished 2026-12-15 22:51 TR)

Computed read-only from `results/m3` (config `configs/m3.yaml`). Rebuild every file here with:
`python scripts/make_tables.py results/m3 --config configs/m3.yaml --out results/m3_final`

- Means: average over the models of a split within each repeat; then mean and sample SD over the 3 repeats.
- `param_error`: mean |log10(estimate/true)| over the scored (identifiable) parameters. `heldout_error`: RMSE of log10 predictions on 5 unseen experiments. `chi2_per_point`: last fit; means are pulled up by a few badly fitted runs, so medians are also given.
- `run` is 1-3 here (folders are run0-run2). `llm_2pass_pass1` exists for training models only.
- `paired_comparisons.csv`: llm minus the other agent, 15 model x repeat pairs, Wilcoxon signed-rank, NOT corrected for multiple comparisons; repeats of one model are not independent, so treat p-values as descriptive.
- `budget_to_target*`: medians count only runs that reached the target, so always report them next to the reached count.
- Budget curve: the last estimate is carried forward after a run stops; starts at the initial guess. Band = SD over 3 repeats.

## Test models, full budget (mean +/- SD)

| agent | param error | held-out | mean chi2/pt | median chi2/pt | budget used | reached 0.3 | reached 0.1 |
|---|---|---|---|---|---|---|---|
| a_optimal | 0.185 +/- 0.110 | 0.098 +/- 0.043 | 3.81 | 0.89 | 98% | 15/15 | 8/15 |
| llm_nostrategy | 0.194 +/- 0.034 | 0.091 +/- 0.023 | 1.14 | 0.83 | 99% | 15/15 | 6/15 |
| llm_2pass | 0.223 +/- 0.092 | 0.115 +/- 0.014 | 2.09 | 0.91 | 100% | 13/15 | 6/15 |
| llm | 0.232 +/- 0.064 | 0.142 +/- 0.037 | 0.91 | 0.85 | 100% | 13/15 | 7/15 |
| llm_anon | 0.267 +/- 0.117 | 0.093 +/- 0.060 | 1.55 | 0.84 | 100% | 10/15 | 6/15 |
| llm_nosens | 0.304 +/- 0.057 | 0.142 +/- 0.011 | 1.47 | 0.78 | 99% | 8/15 | 5/15 |
| random | 0.358 +/- 0.109 | 0.086 +/- 0.009 | 1.32 | 0.91 | 97% | 7/15 | 4/15 |
| round_robin | 0.361 +/- 0.066 | 0.163 +/- 0.021 | 1.91 | 0.93 | 100% | 8/15 | 3/15 |

Initial guess: param error 0.439, held-out 0.826. The `stable` rule and the training models are in `summary_by_agent.csv`.

## What the data support

- llm vs random, test parameter error: lower on average (full budget p=0.041, stable p=0.073). llm vs round_robin: lower (p=0.048 / 0.013). All uncorrected. No detected difference in held-out error.
- No detected benefit of learned lessons on test models (llm vs llm_nostrategy: p=0.72 full budget, 0.49 stable; the direction differs between the stopping rules).
- No detected difference from hiding names (p=0.49 / 0.72), from two passes (p=0.76 / 0.30), or from removing the sensitivity tool (p=0.39 / 0.56). With this sample size, no detected difference is not evidence of equality.
- A-optimal has the lowest mean test parameter error; its difference from llm is not significant (p=0.28 / 0.21).
- MAPK, stable, 3 repeats: Sonnet 0.051 +/- 0.013 vs Haiku 0.092 +/- 0.025 parameter error, at about $0.41 vs $0.015 per run. A-optimal: 0.033 +/- 0.013. MAPK is the development model.

## LLM cost

$4.74 for `results/m3` (including $0.21 for writing lessons), plus $0.135 for the archived old llm_nosens runs and $0.013 for the trial = $4.89 recorded.
