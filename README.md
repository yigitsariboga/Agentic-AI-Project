# Ask, Fit, Reflect

A self-improving LLM agent for calibrating biological ODE models
(DSAI 582 Agentic AI, Boğaziçi University).

The agent buys noisy, budgeted experiments from a hidden "virtual lab" and
uses them to correct its own copy of the model, whose parameters start wrong.

**Status: milestone 1** — virtual lab and the four tools, tested with two
scripted (non-LLM) agents. The LLM planner / executor / reflector come next.

## Quick start (Windows, PowerShell)

1. Install Python 3.10 or newer from <https://www.python.org/downloads/>
   (tick **"Add python.exe to PATH"** during installation).
   Check it in PowerShell: `python --version`
2. Get the code and open its folder:
   ```powershell
   git clone https://github.com/yigitsariboga/Agentic-AI-Project.git
   cd Agentic-AI-Project
   ```
3. Create a private Python environment and install the packages (once):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
   If PowerShell refuses to run `Activate.ps1`, run this once and try again:
   `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
4. Check that everything works (takes a few seconds):
   ```powershell
   python -m pytest -q
   ```
5. Run all experiments of milestone 1:
   ```powershell
   python run.py --config configs/m1.yaml
   ```
   If it stops (closed window, power cut), **run the same command again**: finished
   runs are skipped and an unfinished run continues from its last saved step.
   Useful options: `--models toy`, `--agents random`, `--runs 1`, `--quiet`.
6. Milestone 2, the 11 models (MAPK development model + 10 evaluation models):
   ```powershell
   python run.py --config configs/m2.yaml
   ```
   This takes several hours. Try one model first, e.g. `--models m159 --runs 1`.

On macOS / Linux the steps are the same, except step 3 activates the environment
with `source .venv/bin/activate`.

## What is in the repository

| Path | What it does |
|------|--------------|
| `afr/model.py` | Loads a model (Antimony or SBML) and simulates one experiment with libRoadRunner |
| `afr/lab.py` | The hidden virtual lab: true parameters, noise, cost and budget; makes the agent's wrong starting guess |
| `afr/fitting.py` | Tool `fit_parameters`: multi-start least squares (SciPy) on log scale |
| `afr/sensitivity.py` | Tool `sensitivity`: local sensitivities + Fisher information; profile likelihood for the end-of-run check |
| `afr/tools.py` | The four agent tools with JSON-style inputs/outputs: `run_experiment`, `fit_parameters`, `sensitivity`, `simulate` |
| `afr/agents.py` | Scripted agents: `round_robin` (fixed rule) and `random` (also the random-design baseline) |
| `afr/runner.py` | Runs one agent on one model, saves every step, resumes, computes the metrics |
| `run.py` | One command for all runs of a config file |
| `configs/m1.yaml` | Every setting (noise, budget, costs, fitter, stopping rule, ...) |
| `configs/m2.yaml` | The 11 models: experiment length, measurable species, fixed parameters, species that cannot be changed, train/test split |
| `models/` | `toy_gene_expression.ant` (test model), `BIOMD0000000010_mapk.xml` (Kholodenko 2000), and the 10 evaluation models `BIOMD0000000xxx.xml` (all from BioModels) |
| `tests/` | Automatic checks (`python -m pytest -q`) |
| `results/` | Output: one folder per model / agent / stopping rule / run |

## The task, in short

* **Virtual lab.** A model is loaded and kept hidden. The agent gets the same
  equations but every parameter is multiplied by a random factor between 1/10
  and 10 (log-uniform).
* **Experiment.** The agent may (a) leave the system alone, (b) multiply the
  starting amount of one species by 0.1–10, or (c) knock one species down (hold
  it at 10 % of its starting amount). It chooses which species to measure and
  how many evenly spaced time points (at most 20).
* **Hidden species.** Like in a real lab, only commonly measured forms can be
  measured (toy model: the protein; MAPK: the active form of each level,
  MKKK_P, MKK_PP, MAPK_PP). Interventions may still target hidden species.
* **Noise.** Proportional (log-normal), about 10 %.
* **Cost.** 5 per experiment + 1 per measured value (species × time points).
  Budget = the cost of 6 experiments that measure every measurable species at
  10 time points (90 for the toy model, 210 for the MAPK model).
* **Fitting.** SciPy `least_squares` on log-parameters, 10 starts (one from the
  current estimate), bounds 1/100–100 × the starting guess.
* **Identifiability.** During the run: Fisher-information uncertainty per
  parameter (> 100 % = "not identifiable yet"). After each run: profile likelihood.
* **Stopping.** `stable`: stop when no parameter changes by more than 10 % in two
  experiments in a row. `full_budget`: always spend everything (for comparison).
* **Metrics.** Mean absolute log10 parameter error, log10 prediction error on 5
  held-out experiments the agent never ran, budget used, LLM cost (0 for now).

## Output files

Each run writes `results/<config>/<model>/<agent>/<stopping>/run<k>/`:
`log.jsonl` (one line per experiment: request, noisy data, fit) and
`summary.json` (final metrics). `results/<config>/summary.json` collects all runs.
