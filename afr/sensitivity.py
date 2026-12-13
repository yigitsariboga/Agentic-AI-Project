"""sensitivity: which parameters can we already trust? (Q8)

During a run (fast, every step):
  * local sensitivities: how much does each measured value change (in %)
    when one parameter changes by 1%?
  * Fisher information matrix (FIM) built from those sensitivities, and from
    it the approximate relative uncertainty of every parameter. Above 100%
    a parameter is flagged "not identifiable yet".

At the end of each model (slow, once, for the paper):
  * profile likelihood: fix one parameter at a grid of values, refit the
    others, and see how much worse the fit gets.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares

from .fitting import _species_floor, residuals
from .model import ODEModel

UNIDENTIFIABLE_THRESHOLD = 1.0  # 100 % relative uncertainty
STEP = 1e-4  # 0.01 % change for finite differences (1 % was too coarse for
             # oscillating models: it hid a structural non-identifiability)


def log_sensitivities(model: ODEModel, params: np.ndarray, exp: dict,
                      floor: dict[str, float] | None = None) -> np.ndarray:
    """d log(y) / d log(theta) for one experiment design.

    Shape: (n_points * n_measured, n_params). Central finite differences.
    """
    floor = floor or {}
    eps = np.array([floor.get(s, 1e-12) for s in exp["measure"]])
    cols = []
    for i in range(len(params)):
        up, dn = params.copy(), params.copy()
        up[i] *= np.exp(STEP)
        dn[i] *= np.exp(-STEP)
        y_up = np.log(np.maximum(model.simulate(exp, up), 0) + eps)
        y_dn = np.log(np.maximum(model.simulate(exp, dn), 0) + eps)
        d = (y_up - y_dn) / (2 * STEP)
        cols.append(np.nan_to_num(d, nan=0.0).ravel())
    return np.stack(cols, axis=1)


def fisher_information(model: ODEModel, params: np.ndarray, designs: list[dict],
                       noise_sd: float, floor: dict[str, float] | None = None) -> np.ndarray:
    """FIM = S^T S / sigma^2, summed over all experiment designs."""
    n = len(params)
    fim = np.zeros((n, n))
    for exp in designs:
        s = log_sensitivities(model, params, exp, floor)
        fim += s.T @ s / noise_sd ** 2
    return fim


def relative_uncertainty(fim: np.ndarray) -> np.ndarray:
    """Approximate relative standard deviation of each parameter.

    Directions the data cannot see (tiny eigenvalues) give huge values,
    which is exactly what flags a parameter as not identifiable.
    """
    vals, vecs = np.linalg.eigh(fim)
    inv_vals = 1.0 / np.maximum(vals, 1e-12)
    cov = (vecs * inv_vals) @ vecs.T
    return np.sqrt(np.maximum(np.diag(cov), 0.0))


def influence_table(model: ODEModel, params: np.ndarray, n_points: int = 20) -> dict:
    """Which parameter affects which species (no intervention, all species).

    Value = average |% change of the species| per 1 % change of the parameter.
    """
    exp = {"intervention": {"type": "none"}, "measure": list(model.species),
           "n_points": n_points}
    s = log_sensitivities(model, params, exp)              # (T*S, P)
    s = np.abs(s).reshape(n_points, len(model.species), len(params))
    mean = s.mean(axis=0)                                   # (S, P)
    return {sp: {p: round(float(mean[j, i]), 3) for i, p in enumerate(model.param_ids)}
            for j, sp in enumerate(model.species)}


def sensitivity_report(model: ODEModel, params: np.ndarray, records: list[dict],
                       noise_sd: float, candidate: dict | None = None) -> dict:
    """What the agent's `sensitivity` tool returns."""
    floor = _species_floor(records) if records else None
    designs = [r["experiment"] for r in records]
    fim = fisher_information(model, params, designs, noise_sd, floor)
    unc = relative_uncertainty(fim)
    report = {
        "relative_uncertainty": {p: float(u) for p, u in zip(model.param_ids, unc)},
        "not_identifiable_yet": [p for p, u in zip(model.param_ids, unc)
                                 if u > UNIDENTIFIABLE_THRESHOLD],
        "influence": influence_table(model, params),
    }
    if candidate is not None:
        fim_new = fim + fisher_information(model, params, [candidate], noise_sd, floor)
        unc_new = relative_uncertainty(fim_new)
        report["after_candidate"] = {p: float(u) for p, u in zip(model.param_ids, unc_new)}
        # A-optimal score (lower is better): total parameter variance.
        report["a_optimal_score_now"] = float(np.sum(unc ** 2))
        report["a_optimal_score_after"] = float(np.sum(unc_new ** 2))
    return report


# ---------------------------------------------------------------------------
# Profile likelihood (slow; run once at the end of each model)
# ---------------------------------------------------------------------------
CHI2_95 = 3.84  # chi-square threshold for a 95 % confidence interval, 1 parameter


def profile_likelihood(model: ODEModel, params: np.ndarray, records: list[dict],
                       noise_sd: float, span: float = 10.0, n_grid: int = 5,
                       max_nfev: int = 100) -> dict:
    """For each parameter: is it identifiable, and what is its 95 % interval?

    The parameter is fixed at n_grid values on each side of the estimate (up to
    `span` times larger / smaller); the others are refitted each time.
    """
    floor = _species_floor(records)
    logp = np.log(params)
    base = float(np.sum(residuals(model, params, records, noise_sd, floor) ** 2))
    out = {}
    for i, pid in enumerate(model.param_ids):
        others = [k for k in range(len(params)) if k != i]
        side_results = {}
        for side in (-1, 1):
            x = logp[others].copy()
            lim = None
            for step in range(1, n_grid + 1):
                val = logp[i] + side * np.log(span) * step / n_grid

                def fun(z, val=val):
                    full = logp.copy()
                    full[others] = z
                    full[i] = val
                    return residuals(model, np.exp(full), records, noise_sd, floor)

                if others:
                    sol = least_squares(fun, x, method="trf", max_nfev=max_nfev, diff_step=1e-4)
                    x, chi2 = sol.x, float(np.sum(sol.fun ** 2))
                else:
                    chi2 = float(np.sum(fun(np.zeros(0)) ** 2))
                if chi2 - base > CHI2_95:
                    lim = float(np.exp(val))
                    break
            side_results[side] = lim
        out[pid] = {
            "estimate": float(params[i]),
            "ci95_low": side_results[-1],    # None = no limit found in range
            "ci95_high": side_results[1],
            "identifiable": side_results[-1] is not None and side_results[1] is not None,
        }
    return out
