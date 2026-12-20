# Viva demo (about 5 minutes)

**Browser only (no setup):** open the repository page on GitHub, click the
**Open in Colab** badge at the top of the README, then **Runtime > Run all**
([`viva_demo.ipynb`](viva_demo.ipynb), about 2 minutes, free). The sections
below are the same demo with double-click files on Windows.

Everything is double-click: open the code folder in File Explorer, open the
`demo` folder, double-click a file. Each one opens a black window, prints only
English, and waits for a key press at the end. The files find the code folder
by themselves (spaces in the path are fine) and use the project's Python in
`.venv` if it exists.

| file | what it does | time | cost |
|---|---|---|---|
| `1_free_demo.cmd` | A-optimal baseline on model m159 | ~1 min | free |
| `2_live_llm.cmd` | the three-role LLM agent on m159 | ~1-2 min | ~$0.01 |
| `3_tables.cmd` | rebuilds all tables and figures from the 561 saved runs | seconds | free |
| `4_viewer.cmd` | opens the agent viewer in the browser, in English | - | free |

Demo runs go to `results/m3_demo/` and never touch the saved results.
Running 1 or 2 again starts that demo fresh.

**Before the viva:** sign in to Claude once, so `2_live_llm.cmd` works
(PowerShell in the code folder: `.\ant.exe auth login`, see README step 7).
Then run all four files once at home to check them.

## What to click and what to say

1. **`1_free_demo.cmd`** -
   "The model's parameters start wrong. The agent buys noisy experiments from a
   hidden virtual lab, within a budget. This is the A-optimal baseline: it picks
   the experiment that shrinks parameter uncertainty most. Each line is one
   experiment. At the end, parameter error goes from about 0.31 to about 0.02."
2. **`2_live_llm.cmd`** -
   "Now the LLM agent, Claude Haiku 5.5, with three roles: the planner reads
   the evidence and proposes experiments, the executor calls the tools
   (sensitivity analysis, simulation, choose experiment, finish), and the
   reflector writes lessons for the next model. It stops when the estimate is
   stable. The cost of the run is printed at the end."
   If it fails with an authentication error, run `.\ant.exe auth login` again,
   or show the saved run in the viewer instead.
3. **`4_viewer.cmd`** - a browser tab opens. Pick results folder `m3_demo`,
   tab **Single run**: "Here you can see, step by step, the experiment it
   chose, its reason, and how the error fell." Tab **Lessons**: "These are the
   lessons the reflector wrote." Pick folder `m3` for the full experiment.
   Close the black window to stop the viewer.
4. **`3_tables.cmd`** -
   "All tables and figures in the paper are rebuilt from the saved runs, with
   no LLM calls. The headline: the LLM agent beats random and round-robin
   design on parameter error, but the learned lessons gave no detectable
   benefit on test models; A-optimal design is the strongest."
