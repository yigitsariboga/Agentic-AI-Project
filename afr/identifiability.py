"""Which parameters can be learned at all? (scoring decision, option A)

For each model we imagine a rich "ideal" set of experiments and ask, with the
same Fisher-information check the agent's `sensitivity` tool uses, which
parameters it could pin down. Parameters that stay above 100 % relative
uncertainty even then are left out of the parameter-error score, for every
agent alike. The result is written into the config, so all runs share it.
"""

from __future__ import annotations

import numpy as np

from .model import ODEModel
from .sensitivity import UNIDENTIFIABLE_THRESHOLD, fisher_information, relative_uncertainty


def ideal_designs(intervenable: list[str], measurable: list[str],
                  n_points: int = 20, factor: float = 5.0) -> list[dict]:
    """Baseline + (x factor, / factor, knockdown) for every species, both spacings."""
    ivs = [{"type": "none"}]
    for s in intervenable:
        ivs += [{"type": "initial", "species": s, "factor": factor},
                {"type": "initial", "species": s, "factor": 1 / factor},
                {"type": "knockdown", "species": s}]
    return [{"intervention": iv, "measure": list(measurable), "n_points": n_points,
             "spacing": sp} for iv in ivs for sp in ("even", "early")]


def identifiable_parameters(model: ODEModel, intervenable: list[str],
                            measurable: list[str], noise_sd: float) -> dict:
    designs = ideal_designs(intervenable, measurable)
    # Floor for log-values: 0.1 % of each species' typical level (as in fitting).
    floor = {s: 1e-3 * max(model.reference.get(s, 1.0), 1e-12) for s in measurable}
    fim = fisher_information(model, model.default_params, designs, noise_sd, floor)
    unc = relative_uncertainty(fim)
    return {"identifiable": [p for p, u in zip(model.param_ids, unc)
                             if u <= UNIDENTIFIABLE_THRESHOLD],
            "relative_uncertainty": {p: float(u) for p, u in zip(model.param_ids, unc)}}
