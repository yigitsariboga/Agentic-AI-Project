"""JSON descriptions of the agent's tools, in the form the Claude API expects.

The tools themselves are in afr/tools.py; this file only tells the model what
each tool does and what input it takes. We do not ask the API to enforce
every call; the agent code checks each input itself (lab.check) and sends errors back.
"""

from __future__ import annotations

_INTERVENTION = {
    "type": "object",
    "description": "What to change at the start of the experiment.",
    "properties": {
        "type": {"type": "string", "enum": ["none", "initial", "knockdown"],
                 "description": "none = leave the system alone; initial = multiply the "
                                "starting amount of one species by `factor`; knockdown = "
                                "hold one species at a low level for the whole experiment."},
        "species": {"type": "string",
                    "description": "Species to change (needed for initial and knockdown)."},
        "factor": {"type": "number",
                   "description": "Multiplier for type=initial, within initial_factor_range."},
    },
    "required": ["type"],
    "additionalProperties": False,
}

_EXPERIMENT = {
    "type": "object",
    "properties": {
        "intervention": _INTERVENTION,
        "measure": {"type": "array", "items": {"type": "string"},
                    "description": "Measurable species to record."},
        "n_points": {"type": "integer",
                     "description": "Number of time points (2 .. max_points)."},
        "spacing": {"type": "string", "enum": ["even", "early"],
                    "description": "even = evenly spread; early = dense at the start."},
    },
    "required": ["intervention", "measure", "n_points", "spacing"],
    "additionalProperties": False,
}


def _tool(name: str, description: str, schema: dict) -> dict:
    return {"name": name, "description": description, "input_schema": schema}


RUN_EXPERIMENT = _tool(
    "run_experiment",
    "Buy one noisy experiment from the lab. Costs budget: a fixed fee per experiment "
    "plus a fee per measured value (species x time points). Returns the measured data.",
    _EXPERIMENT)

# Q1-B (Yigit): the executor only *chooses* the experiment; the program buys it,
# fits the parameters and applies the stopping rule, exactly as for the baselines.
CHOOSE_EXPERIMENT = _tool(
    "choose_experiment",
    "Your decision for this step: the next experiment to buy. The program buys it, "
    "refits all parameters to all data, and comes back to you for the next step. "
    "Costs budget (fixed fee per experiment + fee per measured value).",
    {**_EXPERIMENT, "properties": {**_EXPERIMENT["properties"],
                                   "reason": {"type": "string",
                                              "description": "One or two sentences: why this experiment."}},
     "required": _EXPERIMENT["required"] + ["reason"]})

FIT_PARAMETERS = _tool(
    "fit_parameters",
    "Fit the model's parameters to all data bought so far (multi-start least squares). "
    "Returns the new estimate, how much it changed, and how well it fits "
    "(chi2_per_point near 1 = fits as well as the noise allows).",
    {"type": "object", "properties": {}, "additionalProperties": False})

SENSITIVITY = _tool(
    "sensitivity",
    "Which parameters are still uncertain with the data bought so far "
    "(relative_uncertainty > 1 = not pinned down yet), which parameter affects which "
    "species, and, if `candidate` is given, how much that planned experiment would "
    "reduce the uncertainty (a_optimal_score_after vs _now: lower is better). Free.",
    {"type": "object",
     "properties": {"candidate": {**_EXPERIMENT,
                                  "description": "Optional planned experiment to evaluate."}},
     "additionalProperties": False})

SIMULATE = _tool(
    "simulate",
    "Predict what an experiment would show with the current parameter estimate. Free; "
    "buys nothing.",
    _EXPERIMENT)

FINISH = _tool(
    "finish",
    "Stop buying experiments for this model (e.g. when the estimate is good enough "
    "or the remaining budget cannot buy a useful experiment).",
    {"type": "object",
     "properties": {"reason": {"type": "string"}},
     "required": ["reason"],
     "additionalProperties": False})
