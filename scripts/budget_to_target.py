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

Usage:
  python scripts/budget_to_target.py results/m3 --config configs/m3.yaml --target 0.1
(--target is the mean log10 error; 0.1 = parameters off by about 26% on average)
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


if __name__ == "__main__":
    main()
