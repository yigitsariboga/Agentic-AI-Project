"""Training and testing order for the self-improving LLM agent.

For each run k (each run learns on its own, from empty notes):
  1. training models, one after another: the agent solves the model with the
     current strategy.md, then the reflector rewrites strategy.md;
  2. test models (and the development model): solved with the final
     strategy.md, which is frozen (no more reflection).

Files: results/<config>/strategy/<stopping>/run<k>/
    after_<model>.md     strategy notes written after each training model
    after_<model>.json   the reflector's token use and cost
Every step is saved, so the same command resumes where it stopped.
"""

from __future__ import annotations

import json
from pathlib import Path

from .llm import UsageMeter, make_client
from .llm_agent import reflect
from .runner import run_one


def _with_strategy(cfg: dict, text: str) -> dict:
    return {**cfg, "llm": {**cfg["llm"], "strategy_text": text}}


def run_curriculum(cfg: dict, agent_name: str, stopping: str, run_idx: int,
                   out_root: Path, models: list[str] | None = None,
                   verbose: bool = True) -> list[dict]:
    llm = cfg["llm"]
    split = cfg["split"]
    learn = agent_name == "llm"            # ablation 'llm_nostrategy': never reflects
    strat_dir = out_root / "strategy" / stopping / f"run{run_idx}"
    strat_dir.mkdir(parents=True, exist_ok=True)
    strategy = ""
    rows = []

    def wanted(m):
        return models is None or m in models

    for m in split["train"]:
        if wanted(m):
            print(f"[{m} | {agent_name} | {stopping} | run {run_idx} | training]")
            s = run_one(_with_strategy(cfg, strategy), m, agent_name, stopping, run_idx,
                        out_root, verbose)
            rows.append(s)
        if not learn:
            continue
        note = strat_dir / f"after_{m}.md"
        if note.exists():
            strategy = note.read_text(encoding="utf-8")
            continue
        if not wanted(m):
            raise RuntimeError(f"training model {m} has no strategy notes yet; "
                               "run the training models first (they are learned in order)")
        run_dir = out_root / m / agent_name / stopping / f"run{run_idx}"
        steps = [json.loads(x) for x in (run_dir / "log.jsonl").read_text(encoding="utf-8")
                 .splitlines() if x.strip()]
        meter = UsageMeter(llm.get("max_usd"))
        client = make_client(llm.get("roles", {}).get("reflector", llm.get("default", {})))
        strategy = reflect(client, meter, strategy, s, steps,
                           sees_truth=bool(llm.get("reflector_sees_truth", True)),
                           max_lines=int(llm.get("strategy_max_lines", 25)))
        note.write_text(strategy, encoding="utf-8")
        note.with_suffix(".json").write_text(json.dumps(meter.to_dict(), indent=1),
                                             encoding="utf-8")
        if verbose:
            print(f"  reflector wrote {note} (${meter.total_usd:.4f})")

    # Frozen strategy for test models and the development model.
    for m in split["test"] + split.get("development", []):
        if wanted(m):
            print(f"[{m} | {agent_name} | {stopping} | run {run_idx} | test, notes frozen]")
            rows.append(run_one(_with_strategy(cfg, strategy), m, agent_name, stopping,
                                run_idx, out_root, verbose))
    return rows
