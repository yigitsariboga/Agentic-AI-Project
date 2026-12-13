"""Scripted (non-LLM) agents used to test the lab and tools (Q10).

* RoundRobinAgent: first a plain experiment, then raises the starting amount
  of each species x5 in turn; always measures every measurable species at 10 points.
* RandomAgent: picks everything at random. It is also the "random design"
  baseline of the evaluation.

Both only *choose experiments*; fitting and stopping are done by the runner.
"""

from __future__ import annotations

import numpy as np

from .tools import AgentTools


class RoundRobinAgent:
    name = "round_robin"

    def __init__(self, factor: float = 5.0, n_points: int = 10, min_points: int = 2):
        self.factor = factor
        self.n_points = n_points
        self.min_points = min_points

    def next_experiment(self, tools: AgentTools, step: int) -> dict | None:
        species = tools.lab.intervenable
        if step == 0:
            iv = {"type": "none"}
        else:
            iv = {"type": "initial", "species": species[(step - 1) % len(species)],
                  "factor": self.factor}
        # Use 10 points if affordable, otherwise as many as the budget allows.
        lab = tools.lab
        per_point = lab.cost_per_point * len(lab.measurable)
        affordable = int((lab.remaining - lab.cost_per_experiment) // per_point)
        n = min(self.n_points, affordable)
        if n < self.min_points:
            return None
        return {"intervention": iv, "measure": list(lab.measurable), "n_points": n}


class RandomAgent:
    name = "random"

    def __init__(self, seed: int):
        self.seed = seed

    def next_experiment(self, tools: AgentTools, step: int) -> dict | None:
        lab, species = tools.lab, tools.lab.intervenable
        rng = np.random.default_rng([self.seed, step])
        cheapest = lab.cost_per_experiment + lab.cost_per_point
        if lab.remaining < cheapest:
            return None
        for _ in range(100):  # draw until an affordable experiment is found
            kind = rng.choice(["none", "initial", "knockdown"])
            iv: dict = {"type": str(kind)}
            if kind != "none":
                iv["species"] = str(rng.choice(species))
            if kind == "initial":
                lo, hi = lab.factor_range
                iv["factor"] = float(np.exp(rng.uniform(np.log(lo), np.log(hi))))
            k = int(rng.integers(1, len(lab.measurable) + 1))
            measure = [str(s) for s in rng.choice(lab.measurable, size=k, replace=False)]
            n = int(rng.integers(2, lab.max_points + 1))
            spacing = str(rng.choice(["even", "early"]))   # Q3-C: agent picks
            exp = {"intervention": iv, "measure": measure, "n_points": n, "spacing": spacing}
            if lab.cost(exp) <= lab.remaining:
                return exp
        return None


def make_agent(name: str, seed: int):
    if name == "round_robin":
        return RoundRobinAgent()
    if name == "random":
        return RandomAgent(seed)
    raise ValueError(f"unknown agent '{name}'")
