"""Loading and simulating an ODE model with libRoadRunner.

An *experiment* is described by a plain dict (so an LLM can write it later):

    {
      "intervention": {"type": "none"}                                  # or
      "intervention": {"type": "initial", "species": "P", "factor": 5}  # or
      "intervention": {"type": "knockdown", "species": "M"},
      "measure": ["M", "P"],     # which species to measure
      "n_points": 10             # evenly spaced time points in (0, t_end]
    }

"initial": the starting amount of one species is set to `factor` x its
reference amount.
"knockdown": one species is held fixed at a low level (a fraction of its
reference amount) for the whole experiment, like partly silencing a gene.

Reference amount (decision Q2-B): the default starting amount; for a species
that starts at zero (it only appears later), the highest level it reaches in
the default experiment of the original model. Without this, multiplying a zero
start would do nothing and a knockdown would become a full knockout.
"""

from __future__ import annotations

from pathlib import Path

import antimony
import numpy as np
import roadrunner

# Keep libRoadRunner quiet; warnings would flood the console during fitting.
roadrunner.Logger.setLevel(roadrunner.Logger.LOG_ERROR)


def load_sbml(path: str | Path) -> str:
    """Return an SBML string from an Antimony (.ant) or SBML (.xml) file."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    antimony.clearPreviousLoads()
    # SBML files are also passed through Antimony: this turns parameters that
    # belong to a single reaction ("local" parameters, e.g. J0.V1) into normal
    # model parameters (J0_V1) that we can read and change.
    if path.suffix.lower() in (".xml", ".sbml"):
        if antimony.loadSBMLString(text) < 0:
            raise ValueError(f"SBML error in {path}: {antimony.getLastError()}")
        return antimony.getSBMLString(antimony.getMainModuleName())
    if antimony.loadAntimonyString(text) < 0:
        raise ValueError(f"Antimony error in {path}: {antimony.getLastError()}")
    return antimony.getSBMLString(antimony.getMainModuleName())


class ODEModel:
    """One ODE model that can be simulated under different experiments.

    The same class is used for the hidden "true" model in the lab and for the
    agent's own copy; only the parameter values differ.
    """

    def __init__(self, sbml: str, t_end: float, knockdown_level: float = 0.1,
                 param_ids: list[str] | None = None):
        self.sbml = sbml
        self.t_end = float(t_end)
        self.knockdown_level = float(knockdown_level)
        self.rr = roadrunner.RoadRunner(sbml)
        # Make the solver strict enough for fitting with finite differences.
        integ = self.rr.getIntegrator()
        integ.setValue("relative_tolerance", 1e-8)
        integ.setValue("absolute_tolerance", 1e-10)

        self.species = list(self.rr.model.getFloatingSpeciesIds())
        self.default_init = {s: float(self.rr[f"init({s})"]) for s in self.species}
        # Parameters to estimate: given explicitly, or every global parameter
        # that has a positive value and is not set by a rule.
        if param_ids is None:
            ruled = set(self.rr.getAssignmentRuleIds()) | set(self.rr.getRateRuleIds())
            param_ids = [p for p in self.rr.model.getGlobalParameterIds()
                         if p not in ruled and float(self.rr[p]) > 0]
        self.param_ids = list(param_ids)
        self.default_params = np.array([float(self.rr[p]) for p in self.param_ids])
        self._knockdown_rr: dict[str, roadrunner.RoadRunner] = {}
        self.reference = self._reference_amounts()

    # ------------------------------------------------------------------ helpers
    def _reference_amounts(self) -> dict[str, float]:
        """Starting amount, or the peak level for species that start at zero.

        Uses the model's own (true) parameter values, so the hidden model and
        the agent's copy always share the same reference amounts.
        """
        ref = dict(self.default_init)
        zero = [s for s, v in ref.items() if v == 0]
        if zero:
            self.rr.reset()
            out = np.asarray(self.rr.simulate(0.0, self.t_end, 401, zero))
            self.rr.reset()
            for i, sid in enumerate(zero):
                peak = float(np.max(out[:, i]))
                ref[sid] = peak if peak > 0 else 1.0  # never produced: use 1
        return ref

    def _runner_for(self, intervention: dict) -> roadrunner.RoadRunner:
        """A knockdown needs a model copy where that species is held constant."""
        if intervention.get("type") != "knockdown":
            return self.rr
        sid = intervention["species"]
        if sid not in self._knockdown_rr:
            rr = roadrunner.RoadRunner(self.sbml)
            rr.getIntegrator().setValue("relative_tolerance", 1e-8)
            rr.getIntegrator().setValue("absolute_tolerance", 1e-10)
            rr.setBoundary(sid, True)  # reactions no longer change this species
            self._knockdown_rr[sid] = rr
        return self._knockdown_rr[sid]

    def validate(self, exp: dict) -> None:
        """Raise ValueError with a readable message if the experiment is invalid."""
        iv = exp.get("intervention", {"type": "none"})
        kind = iv.get("type", "none")
        if kind not in ("none", "initial", "knockdown"):
            raise ValueError(f"unknown intervention type '{kind}'")
        if kind != "none" and iv.get("species") not in self.species:
            raise ValueError(f"unknown species '{iv.get('species')}'; choose from {self.species}")
        measure = exp.get("measure", [])
        if not measure or any(s not in self.species for s in measure):
            raise ValueError(f"'measure' must be a non-empty list from {self.species}")
        if len(set(measure)) != len(measure):
            raise ValueError("'measure' contains duplicates")
        if exp.get("spacing", "even") not in ("even", "early"):
            raise ValueError("'spacing' must be 'even' or 'early'")
        n = exp.get("n_points")
        if not isinstance(n, (int, np.integer)) or n < 1:
            raise ValueError("'n_points' must be a positive integer")

    def times(self, n_points: int, spacing: str = "even") -> np.ndarray:
        """Measurement times in (0, t_end].

        "even":  evenly spaced, e.g. t_end/10, 2 t_end/10, ... t_end.
        "early": dense at the start, sparse later (geometric from t_end/1000
                 to t_end), to catch fast early peaks.
        """
        if spacing == "even":
            return self.t_end * np.arange(1, n_points + 1) / n_points
        if spacing == "early":
            if n_points == 1:
                return np.array([self.t_end])
            return np.geomspace(self.t_end / 1000, self.t_end, n_points)
        raise ValueError(f"unknown spacing '{spacing}'; use 'even' or 'early'")

    # --------------------------------------------------------------- simulate
    def simulate(self, exp: dict, params: np.ndarray | None = None) -> np.ndarray:
        """Noise-free values, shape (n_points, len(measure)).

        Returns an array of NaN if the solver fails (e.g. extreme parameters).
        """
        iv = exp.get("intervention", {"type": "none"})
        rr = self._runner_for(iv)
        # Starting amounts: defaults, with the intervention applied.
        init = dict(self.default_init)
        if iv.get("type") == "initial":
            init[iv["species"]] = self.reference[iv["species"]] * float(iv["factor"])
        elif iv.get("type") == "knockdown":
            init[iv["species"]] = self.reference[iv["species"]] * self.knockdown_level
        # reset() puts time back to 0 and species back to the model's defaults;
        # then we write parameters and starting amounts directly. (Changing
        # "init(...)" values instead would be ~50x slower in libRoadRunner.)
        rr.reset()
        values = self.default_params if params is None else params
        for pid, val in zip(self.param_ids, values):
            rr[pid] = float(val)
        for sid, val in init.items():
            rr[sid] = val
        # "_times" (internal, never from the agent): simulate at given times,
        # used by the A-optimal baseline to share one solve between designs.
        tt = exp.get("_times")
        tt = self.times(int(exp["n_points"]), exp.get("spacing", "even")) if tt is None \
            else np.asarray(tt, float)
        n = len(tt)
        t = np.concatenate([[0.0], tt])
        try:
            out = rr.simulate(times=t.tolist(), selections=list(exp["measure"]))
        except RuntimeError:
            return np.full((n, len(exp["measure"])), np.nan)
        return np.asarray(out)[1:, :]  # drop t = 0, it is not measured
