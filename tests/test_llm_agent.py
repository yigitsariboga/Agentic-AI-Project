"""The LLM agent inside the real runner, with a scripted (fake) model: no network, no cost."""

import json

import pytest

import afr.llm_agent as la
from afr.llm import ScriptedClient
from afr.runner import run_one


def _call(i, name, **inp):
    return {"type": "tool_use", "id": f"t{i}", "name": name, "input": inp}


EXP_NONE = {"intervention": {"type": "none"}, "measure": ["P"], "n_points": 10,
            "spacing": "even", "reason": "baseline"}
EXP_UP = {"intervention": {"type": "initial", "species": "M", "factor": 5.0},
          "measure": ["P"], "n_points": 10, "spacing": "early", "reason": "raise mRNA"}


@pytest.fixture
def llm_cfg(cfg):
    cfg["fit"]["n_starts"] = 3
    cfg["eval"]["profile_at_end"] = False
    cfg["llm"] = {"default": {"model": "claude-haiku-5-5"}, "max_tool_calls_per_step": 4}
    return cfg


def _script():
    return ScriptedClient([
        [{"type": "text", "text": "Plan: baseline, then raise M."}],          # planner
        [_call(1, "sensitivity")],                                             # step 0
        [_call(2, "choose_experiment", **EXP_NONE)],
        [_call(3, "choose_experiment", **{**EXP_UP, "measure": ["M"]})],      # step 1: hidden -> error
        [_call(4, "choose_experiment", **EXP_UP)],                            # corrected
        [_call(5, "finish", reason="enough")],                                 # step 2
    ])


def test_llm_agent_end_to_end(llm_cfg, tmp_path, monkeypatch):
    client = _script()
    monkeypatch.setattr(la, "make_client", lambda role_cfg: client)
    s = run_one(llm_cfg, "toy", "llm", "full_budget", 0, tmp_path, verbose=False)
    assert s["n_experiments"] == 2
    assert s["stop_reason"] == "agent_finished"
    assert s["plan"].startswith("Plan:")
    assert s["llm_cost_usd"] > 0
    assert set(s["llm_usage"]["by_role"]) == {"planner", "executor"}
    run_dir = tmp_path / "toy" / "llm" / "full_budget" / "run0"
    lines = [json.loads(x) for x in (run_dir / "log.jsonl").read_text().splitlines()]
    assert lines[0]["llm"]["tool_calls"] == ["sensitivity", "choose_experiment"]
    assert lines[1]["record"]["experiment"]["intervention"]["species"] == "M"
    # the error for the hidden species was sent back to the model, not raised
    err_turn = client.calls[4]["messages"][-1]["content"][0]
    assert err_turn["is_error"] is True and "cannot measure" in err_turn["content"]
    # the executor sees the previous experiment's fit result in its prompt
    assert "fit_after" in client.calls[3]["messages"][0]["content"]


def test_llm_agent_resume(llm_cfg, tmp_path, monkeypatch):
    client = _script()
    monkeypatch.setattr(la, "make_client", lambda role_cfg: client)
    full = run_one(llm_cfg, "toy", "llm", "full_budget", 0, tmp_path / "a", verbose=False)

    # crash after step 0: keep one log line, the matching agent state, no summary
    client2 = _script()
    monkeypatch.setattr(la, "make_client", lambda role_cfg: client2)
    run_one(llm_cfg, "toy", "llm", "full_budget", 0, tmp_path / "b", verbose=False)
    d = tmp_path / "b" / "toy" / "llm" / "full_budget" / "run0"
    lines = (d / "log.jsonl").read_text().splitlines()
    (d / "log.jsonl").write_text(lines[0] + "\n")
    st = json.loads((d / "agent_state.json").read_text())
    st["history"] = st["history"][:1]
    st["finished"] = None
    (d / "agent_state.json").write_text(json.dumps(st))
    (d / "summary.json").unlink()

    client3 = ScriptedClient(_script().replies[3:])      # only step 1 and 2 answers
    monkeypatch.setattr(la, "make_client", lambda role_cfg: client3)
    resumed = run_one(llm_cfg, "toy", "llm", "full_budget", 0, tmp_path / "b", verbose=False)
    assert resumed["n_experiments"] == full["n_experiments"]
    assert json.dumps(resumed["estimate"]) == json.dumps(full["estimate"])
    assert client3.replies == []          # no plan was made again
