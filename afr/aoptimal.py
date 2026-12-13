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


def interventions(tools: AgentTools, factors=(0.2, 5.0), knockdown: bool = True) -> list[dict]:
    ivs = [{"type": "none"}]
    for s in tools.lab.intervenable:
        ivs += [{"type": "initial", "species": s, "factor": float(f)} for f in factors]
        if knockdown:
            ivs.append({"type": "knockdown", "species": s})
    return ivs


def measure_options(measurable: list[str]) -> list[list[str]]:
    """Q10-D: all measurable species together, or each one alone."""
    opts = [list(measurable)]
    if len(measurable) > 1:
        opts += [[s] for s in measurable]
    return opts


def a_score(fim: np.ndarray) -> float:
    """Total posterior variance of the log-parameters (lower is better)."""
    prior = np.eye(len(fim)) / PRIOR_LOG_SD ** 2
    return float(np.trace(np.linalg.inv(fim + prior)))


class AOptimalAgent:
    """Q10-D (Yigit): candidates = interventions (none; each species x0.2, x5,
    knockdown) x spacing (even, early) x time points (5, 10, 20) x measured
    species (all, or one alone). All measurement variants of one intervention
    share one sensitivity computation (simulated at the union of their time
    points), so the extra variants cost almost nothing."""

    name = "a_optimal"

    def __init__(self, settings: dict | None = None):
        st = settings or {}
        self.factors = tuple(st.get("factors", (0.2, 5.0)))
        pts = st.get("n_points", [5, 10, 20])
        self.n_points = [int(pts)] if np.isscalar(pts) else [int(n) for n in pts]
        self.spacings = tuple(st.get("spacings", ("even", "early")))
        self.per_cost = bool(st.get("gain_per_cost", True))
        self.last_step_log: dict = {}

    def _score_all(self, tools, fim, now, floor, pts):
        lab, model, est = tools.lab, tools.model, tools.estimate
        meas = list(lab.measurable)
        best, best_val, best_after, n_eval = None, -np.inf, now, 0
        for iv in interventions(tools, self.factors):
            for sp in self.spacings:
                grids = {n: model.times(n, sp) for n in pts}
                union = np.unique(np.concatenate(list(grids.values())))
                base = {"intervention": iv, "measure": meas, "n_points": len(union),
                        "spacing": sp, "_times": union}
                S = log_sensitivities(model, est, base, floor)
                S = S.reshape(len(union), len(meas), -1)
                for n, g in grids.items():
                    rows = S[np.searchsorted(union, g)]
                    for m in measure_options(meas):
                        exp = {"intervention": iv, "measure": m, "n_points": n, "spacing": sp}
                        if lab.cost(exp) > lab.remaining:
                            continue
                        try:
                            lab.check(exp)
                        except ValueError:
                            continue
                        sub = rows[:, [meas.index(x) for x in m], :].reshape(-1, S.shape[2])
                        after = a_score(fim + sub.T @ sub / lab.noise_sd ** 2)
                        n_eval += 1
                        val = (now - after) / lab.cost(exp) if self.per_cost else now - after
                        if val > best_val:
                            best, best_val, best_after = exp, val, after
        return best, best_after, n_eval

    def next_experiment(self, tools: AgentTools, step: int) -> dict | None:
        lab = tools.lab
        floor = _species_floor(tools.records) if tools.records else None
        fim = fisher_information(tools.model, tools.estimate,
                                 [r["experiment"] for r in tools.records], lab.noise_sd, floor)
        now = a_score(fim)
        best, after, n_eval = self._score_all(tools, fim, now, floor, self.n_points)
        if best is None:   # little budget left: try the smallest experiments too
            best, after, n_eval = self._score_all(tools, fim, now, floor, [2, 3, 4])
        self.last_step_log = {"a_score_now": now, "a_score_after": after,
                              "candidates_scored": n_eval}
        return best
