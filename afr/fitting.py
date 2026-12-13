"""fit_parameters: multi-start least-squares fit of the agent's model (Q7).

* Parameters are fitted on a log scale (they are positive and can span
  orders of magnitude).
* Residuals are differences of log values divided by the noise level,
  which matches the proportional noise of the lab (Q4).
* Search bounds: 1/100 .. 100 times the agent's *initial* guess.
* 10 starts: one from the current estimate, the rest random inside the bounds.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares

from .model import ODEModel

FAIL_RESIDUAL = 1e3  # residual used when the solver fails for some parameters


def _species_floor(records: list[dict]) -> dict[str, float]:
    """Small positive value added before taking logs, so zeros do not explode."""
    peak: dict[str, float] = {}
    for r in records:
        vals = np.asarray(r["values"])
        for j, s in enumerate(r["experiment"]["measure"]):
            peak[s] = max(peak.get(s, 0.0), float(np.nanmax(vals[:, j])))
    return {s: 1e-3 * p + 1e-12 for s, p in peak.items()}


def residuals(model: ODEModel, params: np.ndarray, records: list[dict],
              noise_sd: float, floor: dict[str, float] | None = None) -> np.ndarray:
    """Weighted log-residuals for all measured values in `records`."""
    floor = floor or _species_floor(records)
    out = []
    for r in records:
        exp = r["experiment"]
        obs = np.asarray(r["values"])
        pred = model.simulate(exp, params)
        eps = np.array([floor[s] for s in exp["measure"]])
        with np.errstate(invalid="ignore", divide="ignore"):
            res = (np.log(np.maximum(pred, 0) + eps) - np.log(obs + eps)) / noise_sd
        res = np.where(np.isfinite(res), res, FAIL_RESIDUAL)
        out.append(res.ravel())
    return np.concatenate(out) if out else np.zeros(0)


def fit_parameters(model: ODEModel, records: list[dict], current: np.ndarray,
                   center: np.ndarray, noise_sd: float, n_starts: int = 10,
                   bound_factor: float = 100.0, seed: int = 0,
                   max_nfev: int = 200) -> dict:
    """Fit all parameters to all data bought so far.

    current : the agent's current estimate (used as the first start)
    center  : the agent's initial guess (defines the search bounds)
    Returns a dict with the best parameters and a summary of the starts.
    """
    if not records:
        raise ValueError("no data yet: run at least one experiment first")
    floor = _species_floor(records)
    lo = np.log(center) - np.log(bound_factor)
    hi = np.log(center) + np.log(bound_factor)
    rng = np.random.default_rng(seed)

    starts = [np.clip(np.log(current), lo + 1e-9, hi - 1e-9)]
    starts += [rng.uniform(lo, hi) for _ in range(n_starts - 1)]

    def fun(logp):
        return residuals(model, np.exp(logp), records, noise_sd, floor)

    best, costs = None, []
    for x0 in starts:
        sol = least_squares(fun, x0, bounds=(lo, hi), method="trf",
                            x_scale=1.0, max_nfev=max_nfev,
                            # finite-difference step in log space (0.01 %); the
                            # default is too small for an ODE solver's precision
                            diff_step=1e-4)
        chi2 = float(np.sum(sol.fun ** 2))
        costs.append(chi2)
        if best is None or chi2 < best[1]:
            best = (sol.x, chi2)

    n_data = int(sum(np.asarray(r["values"]).size for r in records))
    # How many starts ended (almost) as well as the best one: a simple sign of
    # whether the answer is reliable or the fit has several "valleys".
    agree = int(np.sum(np.asarray(costs) <= best[1] + max(1.0, 0.01 * best[1])))
    return {
        "params": np.exp(best[0]),
        "chi2": best[1],
        "n_data": n_data,
        "starts_agreeing": agree,
        "n_starts": n_starts,
        "all_chi2": costs,
    }
