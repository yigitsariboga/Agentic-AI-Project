"""A-optimal experiment design baseline (classic method, no LLM).

At every step it looks at a fixed list of candidate experiments and buys the
one that, according to the Fisher information matrix (FIM) at the current
estimate, most reduces the total parameter uncertainty (the "A" criterion =
trace of the inverse FIM = sum of the parameters' variances).

A prior term (the starting guess is up to 10x off, i.e. log-sd ~1.33) is added
to the FIM so that parameters no experiment can see do not swamp the score
with near-infinite variances.

Settings (config `aoptimal`): candidate factors, number of time points, and
whether the gain is divided by the experiment's cost.
"""

from __future__ import annotations

import numpy as np

from .fitting import _species_floor
from .sensitivity import fisher_information, log_sensitivities
from .tools import AgentTools

PRIOR_LOG_SD = np.log(10) / np.sqrt(3)   # sd of log-uniform factor in [1/10, 10]


def candidate_experiments(tools: AgentTools, factors=(0.2, 5.0), n_points: int = 10,
                          spacings=("even", "early"), knockdown: bool = True) -> list[dict]:
    lab = tools.lab
    ivs = [{"type": "none"}]
    for s in lab.intervenable:
        ivs += [{"type": "initial", "species": s, "factor": float(f)} for f in factors]
        if knockdown:
            ivs.append({"type": "knockdown", "species": s})
    return [{"intervention": iv, "measure": list(lab.measurable), "n_points": int(n_points),
             "spacing": sp} for iv in ivs for sp in spacings]


def a_score(fim: np.ndarray) -> float:
    """Total posterior variance of the log-parameters (lower is better)."""
    prior = np.eye(len(fim)) / PRIOR_LOG_SD ** 2
    return float(np.trace(np.linalg.inv(fim + prior)))


class AOptimalAgent:
    name = "a_optimal"

    def __init__(self, settings: dict | None = None):
        st = settings or {}
        self.factors = tuple(st.get("factors", (0.2, 5.0)))
        self.n_points = int(st.get("n_points", 10))
        self.per_cost = bool(st.get("gain_per_cost", True))
        self.last_step_log: dict = {}

    def next_experiment(self, tools: AgentTools, step: int) -> dict | None:
        lab, model, est = tools.lab, tools.model, tools.estimate
        floor = _species_floor(tools.records) if tools.records else None
        fim = fisher_information(model, est, [r["experiment"] for r in tools.records],
                                 lab.noise_sd, floor)
        now = a_score(fim)
        best, best_val, best_after = None, -np.inf, now
        for exp in candidate_experiments(tools, self.factors, self.n_points):
            # shrink the experiment if the full one is no longer affordable
            while lab.cost(exp) > lab.remaining and exp["n_points"] > 2:
                exp = {**exp, "n_points": exp["n_points"] - 1}
            if lab.cost(exp) > lab.remaining:
                continue
            try:
                lab.check(exp)
            except ValueError:
                continue
            s = log_sensitivities(model, est, exp, floor)
            after = a_score(fim + s.T @ s / lab.noise_sd ** 2)
            gain = now - after
            val = gain / lab.cost(exp) if self.per_cost else gain
            if val > best_val:
                best, best_val, best_after = exp, val, after
        self.last_step_log = {"a_score_now": now, "a_score_after": best_after}
        return best
