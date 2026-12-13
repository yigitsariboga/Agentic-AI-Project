"""The four tools the agent can call. Inputs and outputs are plain dicts/lists
so that, in the next milestone, an LLM can call them through JSON.

    run_experiment(exp)        buy a noisy experiment from the hidden lab (costs budget)
    fit_parameters()           multi-start least-squares fit on all data so far
    sensitivity(candidate)     which parameters are still uncertain / what a
                               candidate experiment would add
    simulate(exp)              predict an experiment with the current model (free)
"""

from __future__ import annotations

import numpy as np

from .fitting import fit_parameters
from .lab import VirtualLab
from .model import ODEModel
from .sensitivity import sensitivity_report


def _round(x, nd=4):
    return float(f"{float(x):.{nd}g}")


class AgentTools:
    def __init__(self, lab: VirtualLab, agent_model: ODEModel, initial_guess: np.ndarray,
                 fit_settings: dict, seed: int):
        self.lab = lab
        self.model = agent_model               # same equations, wrong numbers
        self.initial_guess = np.asarray(initial_guess, float)
        self.estimate = self.initial_guess.copy()
        self.fit_settings = fit_settings
        self.seed = int(seed)
        self.records: list[dict] = []          # every experiment bought so far
        self.n_fits = 0

    # ---------------------------------------------------------------- helpers
    def params_dict(self, values=None) -> dict:
        values = self.estimate if values is None else values
        return {p: _round(v) for p, v in zip(self.model.param_ids, values)}

    def task_description(self) -> dict:
        """What the agent is told at the start of a task."""
        lab = self.lab
        return {
            "species": self.model.species,
            "measurable_species": self.lab.measurable,
            "intervenable_species": self.lab.intervenable,
            "parameters_to_estimate": self.model.param_ids,
            "initial_guess": self.params_dict(self.initial_guess),
            "default_initial_amounts": {k: _round(v) for k, v in self.model.default_init.items()},
            # Q2-B: interventions scale these (= start amount, or peak level
            # for species that start at zero).
            "reference_amounts": {k: _round(v) for k, v in self.model.reference.items()},
            "t_end": self.model.t_end,
            "budget": lab.budget,
            "cost_rule": f"{lab.cost_per_experiment:g} per experiment + "
                         f"{lab.cost_per_point:g} per measured value (species x time points)",
            "max_points": lab.max_points,
            # Q3-C: each experiment chooses how its time points are spread.
            "spacing_options": {
                "even": "evenly spaced over the experiment (default)",
                "early": "dense at the start, sparse later (catches fast early changes)"},
            "initial_factor_range": list(lab.factor_range),
            "knockdown_level": self.model.knockdown_level,
        }

    # ------------------------------------------------------------------ tools
    def run_experiment(self, exp: dict) -> dict:
        try:
            rec = self.lab.run(exp)
        except ValueError as e:
            return {"error": str(e)}
        self.records.append(rec)
        return rec

    def fit_parameters(self) -> dict:
        try:
            res = fit_parameters(self.model, self.records, current=self.estimate,
                                 center=self.initial_guess,
                                 noise_sd=self.lab.noise_sd,
                                 seed=self.seed * 100_003 + self.n_fits,
                                 **self.fit_settings)
        except ValueError as e:
            return {"error": str(e)}
        old = self.estimate
        self.estimate = res["params"]
        self.n_fits += 1
        change = np.abs(np.log(self.estimate / old))
        return {
            "params": self.params_dict(),
            "max_relative_change": _round(np.exp(change.max()) - 1),
            "chi2": _round(res["chi2"]),
            "n_data": res["n_data"],
            # chi2 close to n_data means the model fits as well as the noise allows.
            "chi2_per_point": _round(res["chi2"] / max(res["n_data"], 1)),
            "starts_agreeing": f"{res['starts_agreeing']}/{res['n_starts']}",
        }

    def sensitivity(self, candidate: dict | None = None) -> dict:
        if candidate is not None:
            try:
                self.model.validate(candidate)
            except ValueError as e:
                return {"error": str(e)}
        rep = sensitivity_report(self.model, self.estimate, self.records,
                                 self.lab.noise_sd, candidate)
        for key in ("relative_uncertainty", "after_candidate"):
            if key in rep:
                rep[key] = {p: _round(v, 3) for p, v in rep[key].items()}
        return rep

    def simulate(self, exp: dict) -> dict:
        try:
            self.model.validate(exp)
        except ValueError as e:
            return {"error": str(e)}
        pred = self.model.simulate(exp, self.estimate)
        return {"experiment": exp,
                "times": self.model.times(int(exp["n_points"]), exp.get("spacing", "even")).tolist(),
                "values": np.round(pred, 6).tolist()}
