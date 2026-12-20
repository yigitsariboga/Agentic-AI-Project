# Ask, Fit, Reflect

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/yigitsariboga/Agentic-AI-Project/blob/main/demo/viva_demo.ipynb) **One-click demo in the browser:** click the badge, then **Runtime > Run all** (about 2 minutes, free, no key, nothing to install).

A self-improving LLM agent for calibrating biological ODE models
(DSAI 582 Agentic AI, Boğaziçi University).

The agent buys noisy, budgeted experiments from a hidden "virtual lab" and
uses them to correct its own copy of the model, whose parameters start wrong.

**Status: finished.** Virtual lab and tools, 11 models, scripted agents, the
three-role LLM agent (planner / executor / reflector), the A-optimal baseline,
ablations, and the full experiment (561 runs, 3 repeats, total LLM cost $4.89).
Results: [`results/m3_final/`](results/m3_final/README.md) (tables and figures)
and [`results/m3/`](results/m3/) (every run, step by step). Paper: `paper/`.

## Short demo (about 1-2 minutes)

After the Quick start below (steps 1-4, plus the Claude sign-in of step 7):

```powershell
# no LLM, free: the A-optimal baseline on one model
python run.py --config configs/m3.yaml --models m159 --agents a_optimal --runs 1 --stopping stable --tag demo
# the LLM agent (Claude Haiku 5.5) on the same model, about $0.01
python run.py --config configs/m3.yaml --models m159 --agents llm --runs 1 --stopping stable --tag demo
```

Each prints the experiments it bought and the parameter error before and after
(e.g. `param error 0.31 -> 0.02`). Output goes to `results/m3_demo/` and never
touches the saved results. To see the agent's reasons, plan and lessons step by
step, open the viewer (see "Watching the agent") and pick the folder `m3_demo`.
Delete `results/m3_demo` to start the demo fresh.

## One-click demo in the browser (Google Colab)

Click the **Open in Colab** badge at the top, then **Runtime > Run all**. The
notebook [`demo/viva_demo.ipynb`](demo/viva_demo.ipynb) downloads the code,
installs the packages, runs the free A-optimal demo live on m159, replays a
saved LLM run on the MAPK model (plan, each experiment with the agent's reason,
error curve), lists the lessons the reflector learned, and rebuilds all tables
and figures from the 561 saved runs. A live LLM run is in the last cell, off by
default (it needs an Anthropic API key). The notebook is saved with its
outputs, so GitHub also shows the results without running anything.
Another browser option: Actions tab > **Run viva demo** > Run workflow (free;
the log shows the demo and the table summary).

## Viva demo: double-click files (Windows)

The folder [`demo/`](demo/VIVA_DEMO.md) has four files to double-click, with
English-only output: `1_free_demo.cmd` (the free demo above), `2_live_llm.cmd`
(the LLM demo above; needs the Claude sign-in), `3_tables.cmd` (rebuild all
tables and figures) and `4_viewer.cmd` (the viewer, opened in English).
What to click and what to say: [`demo/VIVA_DEMO.md`](demo/VIVA_DEMO.md).

## Results in one table

Test models (never seen while learning), full budget, mean ± SD over 3 repeats;
lower is better (log10 error; the initial guess has parameter error 0.44).

| agent | parameter error | held-out prediction error |
|---|---|---|
| A-optimal design (no LLM) | 0.185 ± 0.110 | 0.098 ± 0.043 |
| LLM agent without lessons | 0.194 ± 0.034 | 0.091 ± 0.023 |
| LLM agent, two learning passes | 0.223 ± 0.092 | 0.115 ± 0.014 |
| **LLM agent (main)** | 0.232 ± 0.064 | 0.142 ± 0.037 |
| LLM agent, names hidden | 0.267 ± 0.117 | 0.093 ± 0.060 |
| LLM agent without sensitivity tool | 0.304 ± 0.057 | 0.142 ± 0.011 |
| random design | 0.358 ± 0.109 | 0.086 ± 0.009 |
| round-robin design | 0.361 ± 0.066 | 0.163 ± 0.021 |

The LLM agent beats random and round-robin design on parameter error, but the
learned lessons gave no detectable benefit on the test models; see
`results/m3_final/README.md` for the statistics and the stable stopping rule.
Rebuild every table and figure from the saved runs (a few seconds, no LLM):

```powershell
python scripts/make_tables.py results/m3 --config configs/m3.yaml --out results/m3_final
```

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

7. Milestone 3, the LLM agent (Claude Haiku 5.5). This calls the Claude API and
   costs a little money (every run's cost is saved in its `summary.json`).

   **Sign in to Claude once (browser, no API key in any file):**
   1. Download the `ant` command-line tool for Windows: open
      <https://github.com/anthropics/anthropic-cli/releases>, take the newest
      release, download the zip whose name contains `windows` and `amd64`, unzip it,
      and move `ant.exe` into the project folder (or any folder on your PATH).
   2. In PowerShell, in that folder: `.\ant.exe auth login`
      A browser tab opens: sign in to your Claude Console account
      (console.anthropic.com), pick the organization that has your credit, approve.
      Paste nothing into any chat.
   3. Check: `.\ant.exe auth status` should show an `(active)` Profile line.
      The Python code finds this sign-in by itself. (Alternative: an API key from
      the Console in the `ANTHROPIC_API_KEY` environment variable.)
      If you also use Claude Code and it warns that its own login is expiring, run
      `/login` there first, so Claude Code keeps its own billing.

   **Run:**
   ```powershell
   python run.py --config configs/m3.yaml --agents llm --runs 1
   ```
   The LLM agent learns on the 5 training models in order (strategy notes in
   `results/m3/strategy/`), then solves the test models with frozen notes.
   Interrupted? Run the same command again.

   **Repeats at the same time.** Each repeat learns on its own, so repeats can run
   in parallel in separate PowerShell windows (no activation needed):
   ```powershell
   & .\.venv\Scripts\python.exe run.py --config configs/m3.yaml --run-index 2 --quiet
   & .\.venv\Scripts\python.exe run.py --config configs/m3.yaml --run-index 3 --quiet
   ```
   (repeats are counted from 1; their folders are `run1`, `run2`).

   **All remaining M3 work in one go** (repeats 2 and 3, the corrected repeat 1
   of `llm_nosens`, and the two-pass agent `llm_2pass` x 3 repeats), in three
   windows; run it again at any time, finished work is skipped:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\start_m3_rest.ps1 -AutoResume
   ```
   `-AutoResume` puts a small file in the Startup folder, so after a restart
   (e.g. Windows Update) signing in starts the remaining work again. Remove it
   when everything is done: `... start_m3_rest.ps1 -RemoveAutoResume`.

   Extra agents (not in the default `agents` list, started explicitly):
   `llm_2pass` goes through the training models twice before the test models
   (pass-1 runs are saved as agent `llm_2pass_pass1`); `llm_anon` is the main
   agent with species and parameter names hidden from the LLM (sp1, par1, ...),
   a check that it does not rely on knowing the published models.
   Lessons: main agent in `results/m3/strategy/<stop>/run<k>/`, every other
   learning agent in `results/m3/strategy/<agent>/<stop>/run<k>/`.

   **Re-run the whole experiment** (several hours per repeat; finished runs are
   skipped, so this only fills in what is missing):
   `python run.py --config configs/m3.yaml` (add `--agents llm_2pass llm_anon` for the
   two extra agents). To recompute everything from zero, first rename `results/m3`.

   **Budget to reach a target error** (proposal metric):
   `python scripts/budget_to_target.py results/m3 --config configs/m3.yaml --target 0.1`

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
| `afr/llm.py` | Connection to Claude (official `anthropic` SDK), token and dollar counting, dollar limit |
| `afr/llm_tools.py` | Descriptions of the tools the LLM may call |
| `afr/llm_agent.py` | The three LLM roles: planner (plan once per model), executor (chooses each experiment, may stop early), reflector (rewrites the strategy notes after each training model) |
| `afr/curriculum.py` | Order for the LLM agent: training models with reflection, then test models with frozen notes |
| `afr/aoptimal.py` | A-optimal design baseline (Fisher information, no LLM) |
| `configs/m3.yaml` | Milestone 3 settings: models as m2, plus LLM and A-optimal settings |
| `afr/runner.py` | Runs one agent on one model, saves every step, resumes, computes the metrics |
| `run.py` | One command for all runs of a config file |
| `configs/m1.yaml` | Every setting (noise, budget, costs, fitter, stopping rule, ...) |
| `configs/m2.yaml` | The 11 models: experiment length, measurable species, fixed parameters, species that cannot be changed, train/test split |
| `models/` | `toy_gene_expression.ant` (test model), `BIOMD0000000010_mapk.xml` (Kholodenko 2000), and the 10 evaluation models `BIOMD0000000xxx.xml` (all from BioModels) |
| `scripts/make_tables.py` | Final tables and figures from a results folder |
| `scripts/budget_to_target.py`, `scripts/llm_cost.py` | Budget needed to reach a target error; total LLM cost |
| `scripts/start_m3_rest.ps1` | Starts the remaining M3 work in parallel windows (used on the experiment PC) |
| `viewer.py` | Live page to watch the agent (see below) |
| `tests/` | Automatic checks (`python -m pytest -q`) |
| `results/m3/` | The final experiment: one folder per model / agent / stopping rule / run, plus the lessons in `strategy/` |
| `results/m3_final/` | Tables and figures of the paper, made by `scripts/make_tables.py` |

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
  held-out experiments the agent never ran, budget used, LLM cost.

## Output files

Each run writes `results/<config>/<model>/<agent>/<stopping>/run<k>/`:
`log.jsonl` (one line per experiment: request, noisy data, fit) and
`summary.json` (final metrics). `results/<config>/summary.json` collects all runs.
LLM agents also save `agent_state.json` (plan, token use) and, in every
`log.jsonl` line, `agent_log`: the chosen experiment's reason, the executor's
whole conversation for that step (`conversation`: its text, every tool call and
what the tool answered) and the tokens and dollars of each call (`calls`).
The lessons are in `results/<config>/strategy/<stopping>/run<k>/after_<model>.json`.

## Watching the agent (viewer)

A live page (Turkish or English, switch in the sidebar; opens in Turkish) that reads the result files; it never changes them, so
it can be opened while an experiment is running. In a **second** PowerShell
window, in the code folder:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt      # once: adds streamlit
streamlit run viewer.py
```

The page opens in the browser (<http://localhost:8501>). Tabs: **Genel**
(progress, total cost, every run's result), **Tek deneme** (one run step by
step: plan, experiments and reasons, the agent's tool use, error and parameter
charts, measured data with the fitted curve, LLM calls and tokens) and
**Dersler** (lesson scores after each training model, and what the reflector
added, reworded or removed, with its reasons). It reloads every 15 minutes;
"Yenile" reloads now. Stop it with Ctrl+C.
