"""Every model in configs/m2.yaml loads, simulates and accepts its settings."""
from pathlib import Path

import numpy as np
import pytest
import yaml

from afr.runner import build_task

ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((ROOT / "configs" / "m2.yaml").read_text(encoding="utf-8"))
for _m in CFG["models"].values():
    _m["file"] = str(ROOT / _m["file"])


@pytest.mark.parametrize("name", list(CFG["models"]))
def test_model_loads_and_runs(name):
    mcfg = CFG["models"][name]
    lab, tools = build_task(mcfg, CFG, run_seed=1)
    model = lab.model
    for p in mcfg.get("fixed_parameters", []):
        assert p not in model.param_ids                     # fixed = not estimated
    assert set(mcfg["measurable"]) <= set(model.species)
    assert not set(mcfg.get("no_intervention", [])) & set(lab.intervenable)
    rec = tools.run_experiment({"intervention": {"type": "none"},
                                "measure": list(lab.measurable), "n_points": 10})
    assert "error" not in rec
    assert np.all(np.isfinite(rec["values"]))


def test_no_intervention_is_refused():
    lab, tools = build_task(CFG["models"]["m072"], CFG, run_seed=1)
    rec = tools.run_experiment({"intervention": {"type": "knockdown", "species": "L"},
                                "measure": ["RL"], "n_points": 5})
    assert "cannot intervene" in rec["error"]


def test_zero_start_species_use_reference_amount():
    """Q2-B: a species starting at 0 gets a reference = its peak level."""
    lab, _ = build_task(CFG["models"]["m159"], CFG, run_seed=1)
    m = lab.model
    assert m.default_init["x"] == 0 and m.reference["x"] > 0
    up = m.simulate({"intervention": {"type": "initial", "species": "x", "factor": 5},
                     "measure": ["x"], "n_points": 5})
    base = m.simulate({"intervention": {"type": "none"}, "measure": ["x"], "n_points": 5})
    assert not np.allclose(up, base)                         # no longer a no-op
    kd = m.simulate({"intervention": {"type": "knockdown", "species": "x"},
                     "measure": ["x"], "n_points": 5})
    assert np.allclose(kd, 0.1 * m.reference["x"])           # 10 % of reference, not 0


def test_early_spacing_catches_fast_start():
    """Q3-C: 'early' spacing puts the first points near t = 0."""
    lab, tools = build_task(CFG["models"]["m072"], CFG, run_seed=1)
    exp = {"intervention": {"type": "none"}, "measure": ["RL"], "n_points": 10}
    even = tools.run_experiment({**exp, "spacing": "even"})
    early = tools.run_experiment({**exp, "spacing": "early"})
    assert even["times"][0] == 130 and early["times"][0] < 2
    assert early["times"][-1] == even["times"][-1] == 1300
    bad = tools.run_experiment({**exp, "spacing": "log"})
    assert "spacing" in bad["error"]


def test_split_covers_the_ten_models_once():
    sp = CFG["split"]
    ten = sp["train"] + sp["test"]
    assert len(ten) == len(set(ten)) == 10
    assert set(ten) | set(sp["development"]) == set(CFG["models"])


@pytest.mark.parametrize("name", list(CFG["models"]))
def test_identifiable_lists_match_the_ideal_design_check(name):
    """Q5: the lists in m2.yaml are exactly what scripts/identifiable_lists.py finds."""
    from afr.identifiability import identifiable_parameters
    mcfg = CFG["models"][name]
    lab, _ = build_task(mcfg, CFG, run_seed=0)
    found = identifiable_parameters(lab.model, lab.intervenable, lab.measurable,
                                    lab.noise_sd)["identifiable"]
    listed = mcfg["identifiable"]
    assert found == (lab.model.param_ids if listed == "all" else listed)
