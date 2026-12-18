"""Final tables and figures of the paper, computed from a results folder.

    python scripts/make_tables.py results/m3 --config configs/m3.yaml --out results/m3_final

Reads every run's summary.json and log.jsonl (never changes them) and writes:

* all_runs.csv              one row per run (model, split, agent, stopping rule, repeat, metrics)
* summary_by_agent.csv      per split / stopping rule / agent: mean and SD over the repeats
                            (first average over the models of the split within each repeat,
                            then mean and sample SD over the repeats), plus medians over runs
* per_model.csv             per model: mean and SD over the repeats
* paired_comparisons.csv    llm minus each other agent on the same (model, repeat) pairs,
                            Wilcoxon signed-rank p (not corrected for multiple comparisons)
* error_vs_budget_curve.csv mean parameter error vs share of budget spent (last estimate carried
                            forward after a run stops; starts at the initial guess)
* test_by_agent.png/.svg    test parameter and held-out error per agent (full budget)
* error_vs_budget.png/.svg  the curve for the test models
* llm_cost.txt, budget_to_target.txt / budget_to_target_per_run.csv (via the two other scripts)
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, stdev

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
METRICS = ["param_error", "heldout_error", "chi2_per_point", "budget_frac", "llm_cost_usd"]
GRID = np.round(np.linspace(0, 1, 51), 2)


def split_of(model: str, split: dict) -> str:
    for name in ("train", "test", "development"):
        if model in split.get(name, []):
            return name
    return "other"


def sd(xs):
    return stdev(xs) if len(xs) > 1 else 0.0


def load_runs(root: Path, split: dict) -> tuple[list[dict], dict]:
    rows, paths = [], {}
    for summ in sorted(root.glob("*/*/*/run*/summary.json")):
        s = json.loads(summ.read_text(encoding="utf-8"))
        log = [json.loads(x) for x in (summ.parent / "log.jsonl").read_text(encoding="utf-8").splitlines()
               if x.strip()]
        chi2 = log[-1]["fit"]["chi2_per_point"] if log else float("nan")
        budget = float(s["budget"])
        row = {
            "model": s["model"], "split": split_of(s["model"], split), "agent": s["agent"],
            "stopping": s["stopping"], "run": int(s["run"]) + 1, "stop_reason": s["stop_reason"],
            "n_experiments": s["n_experiments"], "budget_used": s["budget_used"], "budget": budget,
            "budget_frac": s["budget_used"] / budget,
            "param_error_initial": s["param_error_initial"],
            "param_error": s["param_error_final"],
            "heldout_initial": s["heldout_error_initial"],
            "heldout_error": s["heldout_error_final"],
            "chi2_per_point": chi2,
            "n_identifiable": s.get("n_identifiable_learned"), "n_params": s.get("n_params"),
            "llm_cost_usd": s.get("llm_cost_usd") or 0,
        }
        rows.append(row)
        # error after each experiment, as a function of the share of budget spent
        spent, path = 0.0, [(0.0, s["param_error_initial"])]
        for line in log:
            spent += float(line["record"]["cost"])
            path.append((spent / budget, float(line["param_error"])))
        paths[(row["model"], row["agent"], row["stopping"], row["run"])] = path
    return rows, paths


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: round(v, 4 if k in ("chi2_per_point", "chi2_median") else 5) if isinstance(v, float) else v
                        for k, v in r.items()})


def summary_by_agent(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["split"], r["stopping"], r["agent"])].append(r)
    out = []
    for (sp, st, ag), rs in sorted(groups.items()):
        o = {"split": sp, "stopping": st, "agent": ag, "n": len(rs)}
        for m in METRICS:
            per_rep = defaultdict(list)
            for r in rs:
                per_rep[r["run"]].append(float(r[m]))
            reps = [mean(v) for v in per_rep.values()]
            o[f"{m}_mean"], o[f"{m}_sd"] = round(mean(reps), 5), round(sd(reps), 5)
        o["param_error_median"] = round(median(float(r["param_error"]) for r in rs), 5)
        o["heldout_median"] = round(median(float(r["heldout_error"]) for r in rs), 5)
        o["chi2_median"] = round(median(float(r["chi2_per_point"]) for r in rs), 4)
        out.append(o)
    return out


def per_model(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["model"], r["split"], r["stopping"], r["agent"])].append(r)
    out = []
    for (mo, sp, st, ag), rs in sorted(groups.items()):
        o = {"model": mo, "split": sp, "stopping": st, "agent": ag}
        for m in ("param_error", "heldout_error"):
            v = [float(r[m]) for r in rs]
            o[f"{m}_mean"], o[f"{m}_sd"] = round(mean(v), 5), round(sd(v), 5)
        out.append(o)
    return out


def paired(rows):
    from scipy.stats import wilcoxon
    idx = {(r["split"], r["stopping"], r["agent"], r["model"], r["run"]): r for r in rows}
    others = sorted({r["agent"] for r in rows} - {"llm", "llm_sonnet", "llm_2pass_pass1"})
    out = []
    for sp in ("test", "train"):
        for st in ("full_budget", "stable"):
            for other in others:
                for m in ("param_error", "heldout_error"):
                    d = [float(r[m]) - float(idx[(sp, st, other, r["model"], r["run"])][m])
                         for k, r in idx.items()
                         if k[:3] == (sp, st, "llm") and (sp, st, other, k[3], k[4]) in idx]
                    if not d:
                        continue
                    p = wilcoxon(d).pvalue if any(d) else 1.0
                    out.append({"split": sp, "stopping": st, "comparison": f"llm vs {other}",
                                "metric": m, "mean_diff": round(mean(d), 5),
                                "llm_better": sum(x < 0 for x in d), "n": len(d),
                                "wilcoxon_p": round(float(p), 5)})
    return out


def curve(rows, paths):
    def at(path, g):
        e = path[0][1]
        for f, err in path:
            if f <= g + 1e-9:
                e = err
        return e

    groups = defaultdict(lambda: defaultdict(list))
    for r in rows:
        p = paths[(r["model"], r["agent"], r["stopping"], r["run"])]
        groups[(r["split"], r["stopping"], r["agent"])][r["run"]].append(p)
    out = []
    for (sp, st, ag), reps in sorted(groups.items()):
        for g in GRID:
            per_rep = [mean(at(p, g) for p in ps) for ps in reps.values()]
            out.append({"split": sp, "stopping": st, "agent": ag, "budget_frac": float(g),
                        "param_error_mean": round(mean(per_rep), 5),
                        "param_error_sd": round(sd(per_rep), 5)})
    return out


def figures(summary, curve_rows, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    test = [s for s in summary if s["split"] == "test" and s["stopping"] == "full_budget"]
    test.sort(key=lambda s: s["param_error_mean"])
    agents = [s["agent"] for s in test]
    x = np.arange(len(agents))
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.bar(x - 0.2, [s["param_error_mean"] for s in test], 0.4,
           yerr=[s["param_error_sd"] for s in test], capsize=3, label="parameter error")
    ax.bar(x + 0.2, [s["heldout_error_mean"] for s in test], 0.4,
           yerr=[s["heldout_error_sd"] for s in test], capsize=3, label="held-out prediction error")
    ax.set_xticks(x, agents, rotation=30, ha="right")
    ax.set_ylabel("log10 error (lower is better)")
    ax.set_title("Test models, full budget (mean ± SD over 3 repeats)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(out / f"test_by_agent.{ext}", dpi=200)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(8, 3.2), sharey=True)
    for ax, st in zip(axes, ("full_budget", "stable")):
        for ag in sorted({c["agent"] for c in curve_rows}):
            c = [r for r in curve_rows if r["split"] == "test" and r["stopping"] == st and r["agent"] == ag]
            if not c:
                continue
            xs = [r["budget_frac"] for r in c]
            y = np.array([r["param_error_mean"] for r in c])
            e = np.array([r["param_error_sd"] for r in c])
            ax.plot(xs, y, label=ag, linewidth=1.4)
            ax.fill_between(xs, y - e, y + e, alpha=0.12)
        ax.set_title(f"test models, {st} rule")
        ax.set_xlabel("share of budget spent")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("parameter error (log10)")
    axes[1].legend(fontsize=7)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(out / f"error_vs_budget.{ext}", dpi=200)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("results", type=Path)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    split = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))["split"]
    args.out.mkdir(parents=True, exist_ok=True)

    rows, paths = load_runs(args.results, split)
    summary = summary_by_agent(rows)
    curve_rows = curve(rows, paths)
    write_csv(args.out / "all_runs.csv", rows)
    write_csv(args.out / "summary_by_agent.csv", summary)
    write_csv(args.out / "per_model.csv", per_model(rows))
    write_csv(args.out / "paired_comparisons.csv", paired(rows))
    write_csv(args.out / "error_vs_budget_curve.csv", curve_rows)
    figures(summary, curve_rows, args.out)

    cost = subprocess.run([sys.executable, str(HERE / "llm_cost.py"), str(args.results)],
                          capture_output=True, text=True, check=True).stdout
    (args.out / "llm_cost.txt").write_text(cost, encoding="utf-8")
    btt = subprocess.run([sys.executable, str(HERE / "budget_to_target.py"), str(args.results),
                          "--config", args.config, "--target", "0.3", "0.1",
                          "--csv", str(args.out / "budget_to_target_per_run.csv")],
                         capture_output=True, text=True, check=True).stdout
    (args.out / "budget_to_target.txt").write_text(btt, encoding="utf-8")
    print(f"{len(rows)} runs -> {args.out}")


if __name__ == "__main__":
    main()
