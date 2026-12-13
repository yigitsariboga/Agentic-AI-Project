"""An interrupted run, started again, must give the same result."""
import json

from afr.runner import run_one


def test_resume_gives_same_result(cfg, tmp_path):
    cfg["fit"]["n_starts"] = 3
    cfg["eval"]["profile_at_end"] = False
    full = run_one(cfg, "toy", "random", "full_budget", 0, tmp_path / "a", verbose=False)

    run_one(cfg, "toy", "random", "full_budget", 0, tmp_path / "b", verbose=False)
    run_dir = tmp_path / "b" / "toy" / "random" / "full_budget" / "run0"
    lines = (run_dir / "log.jsonl").read_text().splitlines()
    # Simulate a crash: keep only the first 2 steps and delete the summary.
    (run_dir / "log.jsonl").write_text("\n".join(lines[:2]) + "\n")
    (run_dir / "summary.json").unlink()
    resumed = run_one(cfg, "toy", "random", "full_budget", 0, tmp_path / "b", verbose=False)

    assert resumed["n_experiments"] == full["n_experiments"]
    assert json.dumps(resumed["estimate"]) == json.dumps(full["estimate"])
