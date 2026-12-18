"""Proposal metric: budget needed to reach a target parameter error.

For every finished run (results/<cfg>/<model>/<agent>/<stop>/run<k>/), walk
log.jsonl step by step, add up the cost of the experiments bought so far, and
record the budget spent at the first step whose (identifiable) parameter error
is at or below the target. A run that never gets there counts as "not reached".

Output: one row per (split, agent, stopping) with
  reached     how many runs reached the target, out of all runs
  median_frac median budget spent, as a share of the model's budget, over the
              runs that reached it (lower = cheaper)
and a per-run CSV for the paper's tables.

Usage (Yigit, 2026-12-14: table for 0.3 and 0.1, plus a curve):
  python scripts/budget_to_target.py results/m3 --config configs/m3.yaml --target 0.3 0.1 \
      --plot results/m3/budget_curve.png --split test --stopping stable
(--target is the mean log10 error; 0.3 = about 2x off on average, 0.1 = about 26%)

The curve: for each agent, the share of runs whose parameter error is at or
below the target after spending a given share of the budget (one panel per
curve target, 0.5 ... 0.05). Higher and further left = reaches good estimates
with less money.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from statistics import median

import yaml


def first_reach(log_path: Path, target: float) -> tuple[float | None, int | None]:
    spent = 0.0
    for raw in log_path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        line = json.loads(raw)
        spent += float(line["record"]["cost"])
        if line["param_error"] <= target:
            return spent, line["step"] + 1
    return None, None


def split_of(model: str, split: dict) -> str:
    for name in ("train", "test", "development"):
        if model in split.get(name, []):
            return name
    return "other"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("results", type=Path)
    ap.add_argument("--config", required=True)
    ap.add_argument("--target", type=float, nargs="+", required=True)
    ap.add_argument("--csv", type=Path, help="per-run CSV (default: <results>/budget_to_target.csv)")
    ap.add_argument("--plot", type=Path, help="save the curve figure here (PNG or PDF)")
    ap.add_argument("--curve-targets", type=float, nargs="+", default=[0.5, 0.3, 0.2, 0.1, 0.05])
    ap.add_argument("--split", default="test", help="models in the curve (train/test/development)")
    ap.add_argument("--stopping", default="stable", help="stopping rule in the curve")
    args = ap.parse_args()
    split = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))["split"]

    rows = []
    for summ in sorted(args.results.glob("*/*/*/run*/summary.json")):
        log = summ.parent / "log.jsonl"
        if not log.exists():
            continue
        s = json.loads(summ.read_text(encoding="utf-8"))
        for t in args.target:
            spent, n_exp = first_reach(log, t)
            rows.append({"model": s["model"], "agent": s["agent"], "stopping": s["stopping"],
                         "run": s["run"], "split": split_of(s["model"], split), "target": t,
                         "initial_error": s["param_error_initial"],
                         "budget": s["budget"], "budget_to_target": spent,
                         "experiments_to_target": n_exp,
                         "frac_budget": None if spent is None else spent / s["budget"]})

    out = args.csv or args.results / "budget_to_target.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["model"])
        w.writeheader()
        w.writerows(rows)

    groups: dict[tuple, list[dict]] = {}
    for r in rows:
        groups.setdefault((r["target"], r["split"], r["stopping"], r["agent"]), []).append(r)
    print(f"{'target':>6} {'split':<11} {'stopping':<11} {'agent':<16} {'reached':>8} "
          f"{'median share of budget':>22}")
    for (t, sp, st, a), rs in sorted(groups.items()):
        hit = [r["frac_budget"] for r in rs if r["frac_budget"] is not None]
        med = f"{median(hit):.2f}" if hit else "-"
        print(f"{t:>6g} {sp:<11} {st:<11} {a:<16} {len(hit):>3}/{len(rs):<4} {med:>22}")
    print(f"per-run rows: {out}")
    if args.plot:
        plot_curves(args, split)


def error_path(log_path: Path, budget: float) -> list[tuple[float, float]]:
    """(share of budget spent, parameter error) after each experiment."""
    path, spent = [], 0.0
    for raw in log_path.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            line = json.loads(raw)
            spent += float(line["record"]["cost"])
            path.append((spent / budget, float(line["param_error"])))
    return path


def reached_by(path: list[tuple[float, float]], target: float, frac: float) -> bool:
    return any(f <= frac + 1e-12 and e <= target for f, e in path)


def plot_curves(args, split: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    runs: dict[str, list] = {}
    for summ in sorted(args.results.glob("*/*/*/run*/summary.json")):
        s = json.loads(summ.read_text(encoding="utf-8"))
        if split_of(s["model"], split) != args.split or s["stopping"] != args.stopping:
            continue
        if s["agent"].endswith("_pass1"):          # two-pass agent's first-pass training runs
            continue
        log = summ.parent / "log.jsonl"
        if log.exists():
            runs.setdefault(s["agent"], []).append(error_path(log, float(s["budget"])))
    if not runs:
        print(f"no runs for split={args.split}, stopping={args.stopping}: no figure")
        return
    grid = np.linspace(0, 1, 101)
    targets = args.curve_targets
    fig, axes = plt.subplots(1, len(targets), figsize=(3.2 * len(targets), 3.2), sharey=True)
    axes = np.atleast_1d(axes)
    rows = []
    for ax, t in zip(axes, targets):
        for agent in sorted(runs):
            paths = runs[agent]
            y = [np.mean([reached_by(p, t, g) for p in paths]) for g in grid]
            ax.step(grid, y, where="post", label=f"{agent} (n={len(paths)})", linewidth=1.5)
            rows += [{"target": t, "agent": agent, "budget_share": round(g, 2), "share_reached": v}
                     for g, v in zip(grid, y)]
        ax.set_title(f"error <= {t:g}")
        ax.set_xlabel("share of budget spent")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.02)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("share of runs at target")
    axes[-1].legend(fontsize=7, loc="lower right")
    fig.suptitle(f"Budget needed to reach a target error ({args.split} models, {args.stopping} rule)")
    fig.tight_layout()
    args.plot.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.plot, dpi=200)
    with args.plot.with_suffix(".csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"curve: {args.plot} (data: {args.plot.with_suffix('.csv')})")


if __name__ == "__main__":
    main()
