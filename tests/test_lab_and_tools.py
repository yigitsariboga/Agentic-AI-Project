"""Small, fast checks of the virtual lab and the four tools (toy model)."""
import numpy as np

from afr.fitting import fit_parameters
from afr.lab import VirtualLab
from afr.runner import build_task

BASE = {"intervention": {"type": "none"}, "measure": ["M", "P"], "n_points": 10}


def test_parameters_change_the_simulation(toy):
    a = toy.simulate(BASE)
    b = toy.simulate(BASE, toy.default_params * 2)
    assert not np.allclose(a, b)


def test_interventions(toy):
    kd = toy.simulate({"intervention": {"type": "knockdown", "species": "M"},
                       "measure": ["M"], "n_points": 5})
    assert np.allclose(kd, 0.1 * toy.default_init["M"])       # held at 10 % of start
    up = toy.simulate({"intervention": {"type": "initial", "species": "P", "factor": 10},
                       "measure": ["P"], "n_points": 10})
    assert up[0, 0] > toy.simulate({**BASE, "measure": ["P"]})[0, 0]


def make_lab(toy, seed=0):
    return VirtualLab(toy, 0.1, 150, 5, 1, 20, (0.1, 10), seed)


def test_cost_budget_and_noise(toy):
    lab = make_lab(toy)
    assert lab.cost(BASE) == 5 + 2 * 10
    rec = lab.run({**BASE, "n_points": 20})
    obs, clean = np.asarray(rec["values"]), toy.simulate({**BASE, "n_points": 20})
    assert (obs > 0).all()
    assert 0.05 < np.std(np.log(obs / clean)) < 0.15             # ~10 % noise
    assert rec["remaining_budget"] == 150 - 45
    lab.spent = 140
    try:
        lab.run(BASE)
        assert False, "should refuse: not enough budget"
    except ValueError as e:
        assert "budget" in str(e)


def test_same_seed_same_data(toy):
    a, b = make_lab(toy, 3).run(BASE), make_lab(toy, 3).run(BASE)
    assert a["values"] == b["values"]


def test_fit_recovers_toy_parameters(toy):
    lab = make_lab(toy)
    lab.noise_sd = 0.01   # nearly clean data: the fit must find the truth
    exps = [BASE, {"intervention": {"type": "initial", "species": "M", "factor": 5},
                   "measure": ["M", "P"], "n_points": 10}]
    recs = [lab.run(e) for e in exps]
    guess = toy.default_params * np.array([5, 0.2, 3, 0.3])
    res = fit_parameters(toy, recs, guess, guess, 0.01, n_starts=10)
    assert np.allclose(res["params"], toy.default_params, rtol=0.05)


def test_tools_and_identifiability(cfg):
    cfg["models"]["toy"]["measurable"] = None          # this test needs mRNA visible
    lab, tools = build_task(cfg["models"]["toy"], cfg, run_seed=5)
    assert "error" in tools.fit_parameters()                     # no data yet
    assert "error" in tools.run_experiment({**BASE, "measure": ["X"]})
    # Measure only mRNA: protein parameters cannot be learned from that.
    tools.run_experiment({**BASE, "measure": ["M"], "n_points": 10})
    tools.fit_parameters()
    rep = tools.sensitivity()
    assert {"k_tl", "d_p"} <= set(rep["not_identifiable_yet"])
    # A candidate that also measures protein should reduce their uncertainty.
    rep = tools.sensitivity(candidate=BASE)
    assert rep["after_candidate"]["d_p"] < rep["relative_uncertainty"]["d_p"]
    sim = tools.simulate(BASE)                                   # free
    assert len(sim["values"]) == 10 and lab.spent == 15


def test_hidden_species_cannot_be_measured(toy):
    lab = VirtualLab(toy, 0.1, 150, 5, 1, 20, (0.1, 10), 0, measurable=["P"])
    try:
        lab.run(BASE)                      # asks for M, which is hidden
        assert False, "should refuse"
    except ValueError as e:
        assert "cannot measure" in str(e)
    # Interventions on a hidden species are still allowed.
    rec = lab.run({"intervention": {"type": "knockdown", "species": "M"},
                   "measure": ["P"], "n_points": 5})
    assert len(rec["values"]) == 5
