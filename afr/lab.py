"""The virtual lab: a hidden "true" model that sells noisy experiments.

The agent never sees the true parameters. It gets:
  * a copy of the same model whose parameters are wrong (each true value is
    multiplied by a random factor, Q3: between 1/10 and 10, log-uniform),
  * noisy measurements bought with a limited budget (Q4, Q6).
"""

from __future__ import annotations

import numpy as np

from .model import ODEModel


def perturb_parameters(true_params: np.ndarray, max_factor: float,
                       rng: np.random.Generator) -> np.ndarray:
    """Multiply each value by a factor drawn log-uniformly in [1/max_factor, max_factor]."""
    log_f = rng.uniform(-np.log(max_factor), np.log(max_factor), size=len(true_params))
    return true_params * np.exp(log_f)


class VirtualLab:
    def __init__(self, model: ODEModel, noise_sd: float, budget: float,
                 cost_per_experiment: float, cost_per_point: float,
                 max_points: int, factor_range: tuple[float, float], seed: int,
                 measurable: list[str] | None = None,
                 no_intervention: list[str] | None = None):
        self.model = model                     # hidden true model
        # Species the lab can measure (decision Z1/Z2: some are hidden).
        self.measurable = list(measurable) if measurable else list(model.species)
        # Species that cannot be changed by an intervention (bookkeeping
        # variables, or species fixed by the model's design; model_settings.md).
        self.no_intervention = list(no_intervention or [])
        bad = [s for s in self.measurable + self.no_intervention if s not in model.species]
        if bad:
            raise ValueError(f"unknown species in model settings: {bad}")
        self.true_params = model.default_params.copy()
        self.noise_sd = float(noise_sd)        # ~10% proportional noise (Q4)
        self.budget = float(budget)
        self.cost_per_experiment = float(cost_per_experiment)
        self.cost_per_point = float(cost_per_point)
        self.max_points = int(max_points)
        self.factor_range = tuple(factor_range)
        self.seed = int(seed)
        self.spent = 0.0
        self.n_experiments = 0

    # ------------------------------------------------------------------ cost
    @property
    def intervenable(self) -> list[str]:
        """Species an experiment may change (initial amount or knockdown)."""
        return [s for s in self.model.species if s not in self.no_intervention]

    def cost(self, exp: dict) -> float:
        """Q6: fixed fee per experiment + 1 per measured value (species x time points)."""
        return self.cost_per_experiment + self.cost_per_point * len(exp["measure"]) * int(exp["n_points"])

    @property
    def remaining(self) -> float:
        return self.budget - self.spent

    def check(self, exp: dict) -> None:
        """Raise ValueError if the experiment is not allowed or not affordable."""
        self.model.validate(exp)
        hidden = [s for s in exp["measure"] if s not in self.measurable]
        if hidden:
            raise ValueError(f"cannot measure {hidden}; measurable species: {self.measurable}")
        if exp["n_points"] > self.max_points:
            raise ValueError(f"at most {self.max_points} time points per experiment")
        iv = exp.get("intervention", {"type": "none"})
        if iv.get("type", "none") != "none" and iv.get("species") not in self.intervenable:
            raise ValueError(f"cannot intervene on '{iv.get('species')}'; "
                             f"allowed species: {self.intervenable}")
        if iv.get("type") == "initial":
            lo, hi = self.factor_range
            f = float(iv.get("factor", 0))
            if not lo <= f <= hi:
                raise ValueError(f"'factor' must be between {lo} and {hi}")
        if self.cost(exp) > self.remaining + 1e-9:
            raise ValueError(f"experiment costs {self.cost(exp):g} but only "
                             f"{self.remaining:g} budget is left")

    # ------------------------------------------------------------ experiment
    def run(self, exp: dict) -> dict:
        """Simulate the hidden model, add noise, charge the budget, return data."""
        self.check(exp)
        clean = self.model.simulate(exp, self.true_params)
        # Each experiment gets its own random stream, so a resumed run
        # produces exactly the same numbers as an uninterrupted one.
        rng = np.random.default_rng([self.seed, self.n_experiments])
        # Proportional (log-normal) noise: never negative, ~noise_sd relative error.
        noisy = clean * np.exp(self.noise_sd * rng.standard_normal(clean.shape))
        c = self.cost(exp)
        self.spent += c
        self.n_experiments += 1
        return {
            "experiment": exp,
            "times": self.model.times(int(exp["n_points"]), exp.get("spacing", "even")).tolist(),
            "values": noisy.tolist(),        # rows = time points, columns = measure
            "cost": c,
            "remaining_budget": self.remaining,
        }

    def restore(self, records: list[dict]) -> None:
        """Rebuild spending from saved experiment records (used when resuming)."""
        self.spent = float(sum(r["cost"] for r in records))
        self.n_experiments = len(records)
