"""One command to run (or resume) every experiment in a config file.

    python run.py --config configs/m1.yaml

Interrupted? Run the same command again: finished runs are skipped and an
unfinished run continues from its last saved step.
"""

import argparse
import json
from pathlib import Path

import yaml

from afr.curriculum import FROZEN_CHECKS, run_curriculum, run_model_comparison
from afr.llm import BudgetExceeded
from afr.runner import run_one


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--models", nargs="*", help="only these models (default: all)")
    ap.add_argument("--agents", nargs="*", help="only these agents (default: all)")
    ap.add_argument("--runs", type=int, help="override number of runs")
    ap.add_argument("--run-index", type=int, nargs="+", metavar="K",
                    help="only these repeats, counted from 1 (e.g. --run-index 2); lets "
                         "several repeats run at the same time in separate windows")
    ap.add_argument("--stopping", nargs="+", metavar="MODE",
                    help="only these stopping rules (stable, full_budget; default: all)")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--tag", help="save to results/<config>_<tag> (e.g. a small trial)")
    args = ap.parse_args()

    cfg_path = Path(args.config)
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    out_root = Path("results") / (cfg_path.stem + (f"_{args.tag}" if args.tag else ""))
    models = args.models or list(cfg["models"])
    agents = args.agents or cfg["agents"]
    runs = args.runs or cfg["runs"]
    # Repeat numbers shown to people start at 1; folders are run0, run1, run2.
    run_ids = [k - 1 for k in args.run_index] if args.run_index else list(range(runs))

    rows = []

    def report(s):
        print(f"  -> {s['n_experiments']} experiments, budget {s['budget_used']:g}/{s['budget']:g}, "
              f"param error {s['param_error_initial']:.2f} -> {s['param_error_final']:.3f}, "
              f"held-out error {s['heldout_error_initial']:.2f} -> {s['heldout_error_final']:.3f}"
              + (f", LLM ${s['llm_cost_usd']:.4f}" if s.get("llm_cost_usd") else ""))

    # LLM agents learn across models, so they go through the models in the
    # curriculum order (training models first, then frozen test models).
    for a in [a for a in agents if a.startswith("llm") and a not in FROZEN_CHECKS]:
        for mode in cfg.get("llm", {}).get("stopping_modes", cfg["stopping"]["modes"]):
            if args.stopping and mode not in args.stopping:
                continue
            for k in run_ids:
                try:
                    done = run_curriculum(cfg, a, mode, k, out_root, args.models,
                                          verbose=not args.quiet)
                except BudgetExceeded as e:
                    # Safety limit hit: stop this learning chain, keep everything saved.
                    print(f"  !! {e}. Skipping the rest of {a} / {mode} / run {k}. "
                          "Raise llm.max_usd in the config and run again to continue.")
                    continue
                for s in done:
                    report(s)
                    rows.append(s)
    # Q13-B: Sonnet on the development model with the lessons Haiku learned.
    # Memorisation check: Haiku with neutral names on a few models, same lessons.
    for a, key in FROZEN_CHECKS.items():
        if a not in agents or key not in cfg.get("llm", {}):
            continue
        for k in run_ids:
            try:
                for s in run_model_comparison(cfg, k, out_root, verbose=not args.quiet, key=key):
                    report(s)
                    rows.append(s)
            except BudgetExceeded as e:
                print(f"  !! {e}. Skipping {a} run {k}.")
    agents = [a for a in agents if not a.startswith("llm")]

    for m in models:
        for a in agents:
            for mode in cfg["stopping"]["modes"]:
                if args.stopping and mode not in args.stopping:
                    continue
                for k in run_ids:
                    print(f"[{m} | {a} | {mode} | run {k}]")
                    s = run_one(cfg, m, a, mode, k, out_root, verbose=not args.quiet)
                    rows.append(s)
                    report(s)

    # Small summary table for all runs.
    # Parallel windows must not overwrite each other's table: name it after the
    # repeats and agents chosen (plain summary.json for a full run).
    name = "summary"
    if args.run_index:
        name += "_run" + "_".join(str(k) for k in args.run_index)
    if args.agents:
        name += "_" + "-".join(args.agents)
    table = out_root / (name + ".json")
    table.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(f"\nSaved {len(rows)} run summaries to {table}")


if __name__ == "__main__":
    main()
