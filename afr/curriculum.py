"""Training and testing order for the self-improving LLM agent.

For each run k (each run learns on its own, from empty notes):
  1. training models, one after another (own random order per run, Q11-B): the agent solves the model with the
     current strategy.md, then the reflector rewrites strategy.md;
  2. test models (and the development model): solved with the final
     strategy.md, which is frozen (no more reflection).

Files: results/<config>/strategy/<stopping>/run<k>/
    after_<model>.json   lessons (with scores, votes, removed ones), the
                         reflector's raw answer, its token use and cost
    after_<model>.md     the same lessons, readable (strategy.md)
Every step is saved, so the same command resumes where it stopped.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .llm import UsageMeter, make_client
from .llm_agent import reflect, render_strategy, render_strategy_file
from .runner import run_one


def _with_strategy(cfg: dict, text: str) -> dict:
    return {**cfg, "llm": {**cfg["llm"], "strategy_text": text}}


def strategy_dir(out_root: Path, agent_name: str, stopping: str, run_idx: int) -> Path:
    """Where an agent keeps its lessons. The main agent keeps the original place
    (results of run 1 live there); every other learning agent has its own folder,
    so it never reads another agent's lessons."""
    if agent_name == "llm":
        return out_root / "strategy" / stopping / f"run{run_idx}"
    return out_root / "strategy" / agent_name / stopping / f"run{run_idx}"


def train_passes(agent_name: str) -> int:
    """llm_2pass goes through the training models twice (extra condition)."""
    return 2 if agent_name == "llm_2pass" else 1


def run_curriculum(cfg: dict, agent_name: str, stopping: str, run_idx: int,
                   out_root: Path, models: list[str] | None = None,
                   verbose: bool = True) -> list[dict]:
    llm = cfg["llm"]
    split = cfg["split"]
    learn = agent_name != "llm_nostrategy"   # ablation: never reflects, empty notes
    strat_dir = strategy_dir(out_root, agent_name, stopping, run_idx)
    passes = train_passes(agent_name)
    strat_dir.mkdir(parents=True, exist_ok=True)
    lessons: list[dict] = []
    rows = []
    # Q11-B (Yigit): every run sees the training models in its own fixed,
    # seeded random order, so results do not depend on one particular order.
    train = list(split["train"])
    if llm.get("shuffle_train_order", True):
        rng = np.random.default_rng([int(cfg["seed"]), int(run_idx), 11])
        train = [train[i] for i in rng.permutation(len(train))]
    (strat_dir / "train_order.json").write_text(json.dumps(train), encoding="utf-8")

    def wanted(m):
        return models is None or m in models

    for p in range(1, passes + 1):
        # The last pass keeps the plain names (agent folder, after_<m>.json), so
        # tables, the viewer and final_lessons() treat it like the one-pass agent.
        last = p == passes
        run_agent = agent_name if last else f"{agent_name}_pass{p}"
        suffix = "" if last else f"_pass{p}"
        for m in train:
            if wanted(m):
                print(f"[{m} | {run_agent} | {stopping} | run {run_idx} | training, pass {p}/{passes}]")
                s = run_one(_with_strategy(cfg, render_strategy(lessons)), m, run_agent, stopping,
                            run_idx, out_root, verbose)
                rows.append(s)
            if not learn:
                continue
            note = strat_dir / f"after_{m}{suffix}.json"
            if note.exists():
                lessons = json.loads(note.read_text(encoding="utf-8"))["lessons"]
                continue
            if not wanted(m):
                # Later models need this model's lessons: stop this learning chain here.
                print(f"  (training model {m} not selected and not done yet: "
                      f"stopping {agent_name} / {stopping} / run {run_idx} here)")
                return rows
            run_dir = out_root / m / run_agent / stopping / f"run{run_idx}"
            steps = [json.loads(x) for x in (run_dir / "log.jsonl").read_text(encoding="utf-8")
                     .splitlines() if x.strip()]
            meter = UsageMeter(llm.get("max_usd"))
            client = make_client(llm.get("roles", {}).get("reflector", llm.get("default", {})))
            anon = None
            if agent_name == "llm_anon":
                from .llm_agent import Anonymiser
                from .runner import build_task
                _, t = build_task(cfg["models"][m], cfg, int(cfg["seed"]) * 1000 + run_idx)
                anon = Anonymiser(t.model.species, t.model.param_ids)
            lessons, raw = reflect(client, meter, lessons, s, steps,
                                   sees_truth=bool(llm.get("reflector_sees_truth", True)),
                                   model_name=m,
                                   max_active=int(llm.get("max_lessons", 15)), anon=anon)
            note.with_suffix(".md").write_text(render_strategy_file(lessons), encoding="utf-8")
            note.write_text(json.dumps({"lessons": lessons, "reflector_answer": raw,
                                        "usage": meter.to_dict()}, indent=1), encoding="utf-8")
            if verbose:
                print(f"  reflector wrote {note} (${meter.total_usd:.4f})")

    # Frozen strategy for test models and the development model.
    for m in split["test"] + split.get("development", []):
        if wanted(m):
            print(f"[{m} | {agent_name} | {stopping} | run {run_idx} | test, notes frozen]")
            rows.append(run_one(_with_strategy(cfg, render_strategy(lessons)), m, agent_name, stopping,
                                run_idx, out_root, verbose))
    return rows


def final_lessons(out_root: Path, stopping: str, run_idx: int) -> list[dict] | None:
    """Lessons the main LLM agent ended its training with (None if not done yet)."""
    d = strategy_dir(out_root, "llm", stopping, run_idx)
    order = d / "train_order.json"
    if not order.exists():
        return None
    last = d / f"after_{json.loads(order.read_text(encoding='utf-8'))[-1]}.json"
    return json.loads(last.read_text(encoding="utf-8"))["lessons"] if last.exists() else None


# Extra agents that reuse the main agent's final lessons (frozen, no reflection):
# agent name -> config key under `llm`.
FROZEN_CHECKS = {"llm_sonnet": "model_comparison",   # Q13-B: stronger LLM
                 "llm_anon": "anon_check"}           # memorisation check: neutral names


def run_model_comparison(cfg: dict, run_idx: int, out_root: Path,
                         verbose: bool = True, key: str = "model_comparison") -> list[dict]:
    """Q13-B (Yigit): stronger model (Sonnet) as planner and executor, using the
    lessons the Haiku agent learned in the same run; frozen, no reflection.
    With key="anon_check": the same Haiku agent with hidden species/parameter
    names, on a few models, to test whether the LLM recognises known models."""
    comp = cfg["llm"][key]
    lessons = final_lessons(out_root, comp["stopping"], run_idx)
    if lessons is None:
        print(f"  ({comp['agent']}: run {run_idx} of the main llm agent has not finished "
              "training yet; skipping for now)")
        return []
    llm = {**cfg["llm"], "roles": {**cfg["llm"].get("roles", {}), **comp.get("roles", {})},
           "max_usd": comp.get("max_usd", cfg["llm"].get("max_usd"))}
    sub = {**cfg, "llm": {**llm, "strategy_text": render_strategy(lessons)}}
    rows = []
    for m in comp["models"]:
        print(f"[{m} | {comp['agent']} | {comp['stopping']} | run {run_idx} | Haiku's notes]")
        rows.append(run_one(sub, m, comp["agent"], comp["stopping"], run_idx, out_root, verbose))
    return rows
