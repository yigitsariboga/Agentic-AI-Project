"""Runs one agent on one model and saves every step, so runs can be resumed.

Folder per run: results/<config>/<model>/<agent>/<stopping>/run<k>/
    log.jsonl     one line per experiment (data + fit), written immediately
    summary.json  written at the end; if it exists the run is skipped
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .agents import make_agent
from .lab import VirtualLab, perturb_parameters
from .model import ODEModel, load_sbml
from .sensitivity import profile_likelihood, sensitivity_report
from .tools import AgentTools


def build_task(model_cfg: dict, cfg: dict, run_seed: int):
    """Create the hidden lab and the agent's tools for one run."""
    sbml = load_sbml(model_cfg["file"])
    lab_cfg = cfg["lab"]
    true_model = ODEModel(sbml, model_cfg["t_end"], lab_cfg["knockdown_level"],
                          model_cfg.get("parameters"))
    # Parameters kept at their true value (e.g. Hill coefficients, decision M1).
    fixed = set(model_cfg.get("fixed_parameters", []))
    if fixed:
        true_model = ODEModel(sbml, model_cfg["t_end"], lab_cfg["knockdown_level"],
                              [p for p in true_model.param_ids if p not in fixed])
    agent_model = ODEModel(sbml, model_cfg["t_end"], lab_cfg["knockdown_level"],
                           true_model.param_ids)
    measurable = model_cfg.get("measurable") or list(true_model.species)
    budget = lab_cfg.get("budget")
    if budget is None:  # M2: scale with the number of *measurable* species
        budget = lab_cfg["budget_full_experiments"] * (
            lab_cfg["cost_per_experiment"]
            + lab_cfg["cost_per_point"] * lab_cfg["budget_points"] * len(measurable))
    lab = VirtualLab(true_model, lab_cfg["noise_sd"], budget,
                     lab_cfg["cost_per_experiment"], lab_cfg["cost_per_point"],
                     lab_cfg["max_points"], lab_cfg["initial_factor_range"], run_seed, measurable,
                     model_cfg.get("no_intervention"))
    rng = np.random.default_rng([run_seed, 999])
    guess = perturb_parameters(true_model.default_params, lab_cfg["perturbation_factor"], rng)
    tools = AgentTools(lab, agent_model, guess, cfg["fit"], run_seed)
    return lab, tools


def heldout_experiments(model: ODEModel, n: int, seed: int,
                        measurable: list[str], intervenable: list[str]) -> list[dict]:
    """Fixed experiments the agent never runs, used to test predictions."""
    rng = np.random.default_rng([seed, 4242])
    exps = []
    for _ in range(n):
        kind = str(rng.choice(["initial", "knockdown"]))
        iv = {"type": kind, "species": str(rng.choice(intervenable))}
        if kind == "initial":
            iv["factor"] = float(np.exp(rng.uniform(np.log(0.1), np.log(10))))
        # Predictions are checked on the species a lab could measure.
        exps.append({"intervention": iv, "measure": list(measurable), "n_points": 20})
    return exps


def prediction_error(true_model: ODEModel, agent_model: ODEModel, params, true_params,
                     exps: list[dict]) -> float:
    """RMSE of log10 predictions vs. the noise-free truth on held-out experiments."""
    errs = []
    for e in exps:
        t = true_model.simulate(e, true_params)
        p = agent_model.simulate(e, params)
        floor = 1e-3 * np.nanmax(np.abs(t), axis=0) + 1e-12
        with np.errstate(invalid="ignore", divide="ignore"):
            d = np.log10(np.maximum(p, 0) + floor) - np.log10(np.maximum(t, 0) + floor)
        errs.append(np.where(np.isfinite(d), d, 3.0).ravel())
    return float(np.sqrt(np.mean(np.concatenate(errs) ** 2)))


def param_error(est, true, mask=None) -> float:
    """Mean absolute log10 error: 0 = perfect, 1 = off by 10x on average.

    `mask` (bool per parameter) limits the score to identifiable parameters (Q5).
    """
    err = np.abs(np.log10(np.asarray(est) / np.asarray(true)))
    return float(np.mean(err if mask is None else err[np.asarray(mask)]))


def identifiable_mask(model_cfg: dict, param_ids: list[str]) -> np.ndarray:
    """Q5: which parameters are scored ('all' or a list in the config)."""
    ids = model_cfg.get("identifiable", "all")
    if ids == "all":
        return np.ones(len(param_ids), dtype=bool)
    unknown = set(ids) - set(param_ids)
    if unknown:
        raise ValueError(f"identifiable list has unknown parameters: {sorted(unknown)}")
    return np.array([p in ids for p in param_ids])


def make_run_agent(cfg: dict, agent_name: str, seed: int):
    """Scripted agents come from agents.py; 'llm' is the three-role LLM agent."""
    if agent_name in ("llm", "llm_nosens", "llm_sonnet", "llm_anon") or agent_name.startswith("llm_2pass"):
        from .llm_agent import LLMAgent, load_strategy
        llm_cfg = cfg["llm"]
        if agent_name == "llm_nosens":     # ablation: no sensitivity tool (still learns)
            llm_cfg = {**llm_cfg, "use_sensitivity": False}
        if agent_name == "llm_anon":       # memorisation check: names hidden from the LLM
            llm_cfg = {**llm_cfg, "anonymise": True}
        text = llm_cfg.get("strategy_text")
        if text is None:
            text = load_strategy(llm_cfg.get("strategy_file", ""))
        return LLMAgent(llm_cfg, text)
    if agent_name == "llm_nostrategy":     # ablation: never reads or writes notes
        from .llm_agent import LLMAgent
        return LLMAgent(cfg["llm"], "")
    if agent_name == "a_optimal":
        from .aoptimal import AOptimalAgent
        return AOptimalAgent(cfg.get("aoptimal"))
    return make_agent(agent_name, seed)


def run_one(cfg: dict, model_name: str, agent_name: str, stopping: str, run_idx: int,
            out_root: Path, verbose: bool = True) -> dict:
    out = out_root / model_name / agent_name / stopping / f"run{run_idx}"
    summary_path = out / "summary.json"
    if summary_path.exists():
        return json.loads(summary_path.read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "log.jsonl"

    run_seed = int(cfg["seed"]) * 1000 + run_idx
    lab, tools = build_task(cfg["models"][model_name], cfg, run_seed)
    agent = make_run_agent(cfg, agent_name, run_seed)
    state_path = out / "agent_state.json"      # LLM agents: plan, notes, token use
    mask = identifiable_mask(cfg["models"][model_name], tools.model.param_ids)
    stop_cfg = cfg["stopping"]

    # ---- resume: replay what was already saved -----------------------------
    steps, stable = [], 0
    if log_path.exists():
        with log_path.open(encoding="utf-8") as f:
            steps = [json.loads(line) for line in f if line.strip()]
    if steps:
        tools.records = [s["record"] for s in steps]
        lab.restore(tools.records)
        tools.estimate = np.array(steps[-1]["estimate"])
        tools.n_fits = len(steps)
        stable = steps[-1]["stable_count"]
        if hasattr(agent, "restore") and state_path.exists():
            agent.restore(json.loads(state_path.read_text(encoding="utf-8")))
        if verbose:
            print(f"  resuming {out} from step {len(steps)}")

    # ---- main loop ------------------------------------------------------------
    reason = "budget"
    step = len(steps)
    while True:
        if stopping == "stable" and stable >= stop_cfg["consecutive"]:
            reason = "stable"
            break
        exp = agent.next_experiment(tools, step)
        if exp is None:
            if getattr(agent, "finished", None) not in (None, "budget"):
                reason = "agent_finished"
            break
        rec = tools.run_experiment(exp)
        if "error" in rec:
            raise RuntimeError(f"agent asked for an invalid experiment: {rec['error']}")
        fit = tools.fit_parameters()
        if hasattr(agent, "observe"):
            agent.observe(rec, fit)
        # Q9: "stable" = no parameter changed by more than the threshold.
        if step > 0 and fit["max_relative_change"] < stop_cfg["threshold"]:
            stable += 1
        else:
            stable = 0
        line = {"step": step, "record": rec, "fit": fit, "estimate": tools.estimate.tolist(),
                "param_error": param_error(tools.estimate, lab.true_params, mask),
                "param_error_all": param_error(tools.estimate, lab.true_params),
                "stable_count": stable}
        if hasattr(agent, "last_step_log"):
            line["agent_log"] = agent.last_step_log
        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line) + "\n")
        if hasattr(agent, "state"):
            state_path.write_text(json.dumps(agent.state(), indent=1), encoding="utf-8")
        if verbose:
            print(f"  step {step}: cost {rec['cost']:g}, left {lab.remaining:g}, "
                  f"param error {line['param_error']:.3f}, change {fit['max_relative_change']:.2f}")
        step += 1

    # ---- final evaluation -------------------------------------------------------
    true_model, model = lab.model, tools.model
    hold = heldout_experiments(true_model, cfg["eval"]["n_heldout"], cfg["seed"], lab.measurable,
                               lab.intervenable)
    sens = sensitivity_report(model, tools.estimate, tools.records, lab.noise_sd) \
        if tools.records else {}
    summary = {
        "model": model_name, "agent": agent_name, "stopping": stopping, "run": run_idx,
        "stop_reason": reason,
        "n_experiments": len(tools.records),
        "budget_used": lab.spent,
        "budget": lab.budget,
        "param_ids": model.param_ids,
        "true_params": lab.true_params.tolist(),
        "initial_guess": tools.initial_guess.tolist(),
        "estimate": tools.estimate.tolist(),
        "scored_params": [p for p, m in zip(model.param_ids, mask) if m],
        # Q5: main score = identifiable parameters only; "_all" kept for reference.
        "param_error_initial": param_error(tools.initial_guess, lab.true_params, mask),
        "param_error_final": param_error(tools.estimate, lab.true_params, mask),
        "param_error_all_initial": param_error(tools.initial_guess, lab.true_params),
        "param_error_all_final": param_error(tools.estimate, lab.true_params),
        "heldout_error_initial": prediction_error(true_model, model, tools.initial_guess,
                                                  lab.true_params, hold),
        "heldout_error_final": prediction_error(true_model, model, tools.estimate,
                                                lab.true_params, hold),
        "not_identifiable_fim": sens.get("not_identifiable_yet", []),
        # Q5-C: how many parameters this run's own data made identifiable.
        "n_identifiable_learned": (len(model.param_ids)
                                   - len(sens.get("not_identifiable_yet", model.param_ids))),
        "n_params": len(model.param_ids),
        "llm_cost_usd": agent.meter.total_usd if hasattr(agent, "meter") else 0.0,
    }
    if hasattr(agent, "meter"):
        summary["llm_usage"] = agent.meter.to_dict()
        summary["strategy_used"] = agent.strategy
        summary["plan"] = agent.plan
        state_path.write_text(json.dumps(agent.state(), indent=1), encoding="utf-8")
    if cfg["eval"].get("profile_at_end") and tools.records:
        summary["profile_likelihood"] = profile_likelihood(
            model, tools.estimate, tools.records, lab.noise_sd,
            n_grid=cfg["eval"].get("profile_grid", 5))
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
