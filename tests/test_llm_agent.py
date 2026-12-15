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
    assert lines[0]["agent_log"]["tool_calls"] == ["sensitivity", "choose_experiment"]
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


def test_curriculum_reflects_then_freezes(llm_cfg, tmp_path, monkeypatch):
    from afr.curriculum import run_curriculum
    llm_cfg["models"]["toy_b"] = dict(llm_cfg["models"]["toy"])
    llm_cfg["split"] = {"train": ["toy"], "test": ["toy_b"]}
    one_model = [
        [{"type": "text", "text": "Plan."}],
        [_call(1, "choose_experiment", **EXP_NONE)],
        [_call(2, "finish", reason="enough")],
    ]
    update = {"votes": [], "new_lessons": ["LESSON: perturb M"]}
    client = ScriptedClient(one_model + [[_call(9, "update_lessons", **update)]] + one_model)
    monkeypatch.setattr(la, "make_client", lambda role_cfg: client)
    import afr.curriculum as cur
    monkeypatch.setattr(cur, "make_client", lambda role_cfg: client)
    rows = run_curriculum(llm_cfg, "llm", "full_budget", 0, tmp_path, verbose=False)
    assert [r["model"] for r in rows] == ["toy", "toy_b"]
    note = tmp_path / "strategy" / "full_budget" / "run0" / "after_toy.md"
    assert "[id 1, score 1] LESSON: perturb M" in note.read_text()
    # reflector saw the true score (Q3 default) ...
    assert "parameter_error_end" in client.calls[3]["messages"][0]["content"]
    # ... and the test model's planner read the lesson
    assert "LESSON" in client.calls[4]["messages"][0]["content"]
    assert rows[1]["strategy_used"].strip() == "- (score 1) LESSON: perturb M"
    # running again does nothing new (everything saved)
    assert len(run_curriculum(llm_cfg, "llm", "full_budget", 0, tmp_path, verbose=False)) == 2


def test_a_optimal_runs(cfg, tmp_path):
    cfg["fit"]["n_starts"] = 3
    cfg["eval"]["profile_at_end"] = False
    s = run_one(cfg, "toy", "a_optimal", "stable", 0, tmp_path, verbose=False)
    assert s["n_experiments"] >= 2
    lines = [json.loads(x) for x in
             (tmp_path / "toy" / "a_optimal" / "stable" / "run0" / "log.jsonl").read_text().splitlines()]
    assert lines[0]["agent_log"]["a_score_after"] < lines[0]["agent_log"]["a_score_now"]


def test_scored_lessons_update():
    from afr.llm_agent import apply_update, render_strategy, render_strategy_file
    L = apply_update([], {"votes": [], "new_lessons": ["a", "b"]}, "m1", 25)
    L = apply_update(L, {"votes": [{"id": 1, "vote": 1, "why": "ok"},
                                   {"id": 2, "vote": -1, "why": "misled"}],
                         "new_lessons": ["c"]}, "m2", 25)
    assert render_strategy(L).splitlines() == ["- (score 2) a", "- (score 1) c"]
    assert "removed after m2] b (why: misled)" in render_strategy_file(L)
    # cap: only the best lesson stays active
    L = apply_update(L, {"votes": [{"id": 1, "vote": 0, "why": ""},
                                   {"id": 3, "vote": 0, "why": ""}], "new_lessons": []}, "m3", 1)
    assert render_strategy(L) == "- (score 2) a"


def test_reflector_must_vote_on_every_lesson():
    from afr.llm import UsageMeter
    from afr.llm_agent import reflect
    lessons = [{"id": 1, "text": "x", "score": 1}]
    client = ScriptedClient([
        [_call(1, "update_lessons", votes=[], new_lessons=["y"])],               # rejected
        [_call(2, "update_lessons", votes=[{"id": 1, "vote": 1, "why": "w"}], new_lessons=[])],
    ])
    summary = {"n_params": 4, "stop_reason": "stable", "budget_used": 50, "budget": 90,
               "param_error_initial": .5, "param_error_final": .1,
               "heldout_error_initial": .5, "heldout_error_final": .1}
    new, raw = reflect(client, UsageMeter(), lessons, summary, [], True, "toy")
    assert new[0]["score"] == 2 and raw["votes"][0]["id"] == 1


def test_a_optimal_shared_solve_matches_direct(cfg):
    """Slicing one union-grid sensitivity run gives the same rows as a direct run."""
    import numpy as np
    from afr.runner import build_task
    from afr.sensitivity import log_sensitivities
    _, tools = build_task(cfg["models"]["toy"], cfg, 1000)
    m, est = tools.model, tools.estimate
    iv = {"type": "initial", "species": "M", "factor": 5.0}
    for sp in ("even", "early"):
        grids = {n: m.times(n, sp) for n in (5, 10, 20)}
        union = np.unique(np.concatenate(list(grids.values())))
        S = log_sensitivities(m, est, {"intervention": iv, "measure": ["M", "P"],
                                       "n_points": len(union), "spacing": sp,
                                       "_times": union}).reshape(len(union), 2, -1)
        for n, g in grids.items():
            direct = log_sensitivities(m, est, {"intervention": iv, "measure": ["P"],
                                                "n_points": n, "spacing": sp})
            sliced = S[np.searchsorted(union, g)][:, [1], :].reshape(-1, S.shape[2])
            assert np.allclose(direct, sliced, rtol=1e-4, atol=1e-6)


def test_ablation_no_sensitivity_hides_tool(llm_cfg, tmp_path, monkeypatch):
    client = ScriptedClient([
        [{"type": "text", "text": "Plan."}],
        [_call(1, "sensitivity")],                      # not offered -> error back
        [_call(2, "finish", reason="done")],
    ])
    monkeypatch.setattr(la, "make_client", lambda role_cfg: client)
    run_one(llm_cfg, "toy", "llm_nosens", "full_budget", 0, tmp_path, verbose=False)
    names = [t["name"] for t in client.calls[1]["tools"]]
    assert "sensitivity" not in names and "simulate" in names
    assert client.calls[2]["messages"][-1]["content"][0]["is_error"] is True


def test_model_comparison_uses_learned_lessons(llm_cfg, tmp_path, monkeypatch):
    from afr.curriculum import run_model_comparison
    d = tmp_path / "strategy" / "stable" / "run0"
    d.mkdir(parents=True)
    (d / "train_order.json").write_text('["toy"]')
    (d / "after_toy.json").write_text(json.dumps(
        {"lessons": [{"id": 1, "text": "HAIKU LESSON", "score": 2}]}))
    llm_cfg["llm"]["model_comparison"] = {
        "agent": "llm_sonnet", "models": ["toy"], "stopping": "stable",
        "roles": {"executor": {"model": "claude-sonnet-5-5"}}, "max_usd": 1.0}
    seen_roles = []
    client = ScriptedClient([[{"type": "text", "text": "Plan."}],
                             [_call(1, "finish", reason="x")]], model="claude-sonnet-5-5")

    def fake(role_cfg):
        seen_roles.append(role_cfg.get("model"))
        return client
    monkeypatch.setattr(la, "make_client", fake)
    rows = run_model_comparison(llm_cfg, 0, tmp_path, verbose=False)
    assert rows[0]["agent"] == "llm_sonnet"
    assert "HAIKU LESSON" in rows[0]["strategy_used"]
    assert "claude-sonnet-5-5" in seen_roles
    assert run_model_comparison(llm_cfg, 1, tmp_path, verbose=False) == []  # not trained yet


def test_llm_agent_logs_conversation_and_calls(llm_cfg, tmp_path, monkeypatch):
    """The viewer reads every tool call, tool answer and per-call token count."""
    client = _script()
    monkeypatch.setattr(la, "make_client", lambda role_cfg: client)
    run_one(llm_cfg, "toy", "llm", "full_budget", 0, tmp_path, verbose=False)
    d = tmp_path / "toy" / "llm" / "full_budget" / "run0"
    lines = [json.loads(x) for x in (d / "log.jsonl").read_text().splitlines()]
    log0 = lines[0]["agent_log"]
    assert len(log0["calls"]) == 2 and log0["calls"][0]["input_tokens"] == 1000
    assert abs(sum(c["usd"] for c in log0["calls"]) - log0["usd"]) < 1e-6
    conv = log0["conversation"]
    assert [m["role"] for m in conv] == ["assistant", "user", "assistant", "user"]
    assert conv[0]["content"][0] == {"type": "tool_use", "name": "sensitivity", "id": "t1",
                                     "input": {}}
    assert conv[1]["content"][0]["type"] == "tool_result"
    # the step that ended with `finish` and the planner call are kept in the state
    st = json.loads((d / "agent_state.json").read_text())
    assert st["finish_step_log"]["finish_reason"] == "enough"
    assert len(st["plan_log"]["calls"]) == 1


def test_namer_round_trip():
    from afr.anonymize import Namer
    nm = Namer(["x", "MAPK_PP"], ["k1x", "v8_Ki8"])
    shown = nm.anon({"measure": ["x", "MAPK_PP"], "v8_Ki8": 2.0,
                     "error": "species 'x' cannot be measured; max 5"})
    assert shown == {"measure": ["sp1", "sp2"], "par2": 2.0,
                     "error": "species 'sp1' cannot be measured; max 5"}
    assert nm.real(shown)["measure"] == ["x", "MAPK_PP"]
    with pytest.raises(ValueError):
        Namer(["par1"], ["k"])          # neutral name already used as a real name


def test_anonymized_agent_never_sees_real_names(llm_cfg, tmp_path, monkeypatch):
    from afr.runner import build_task
    _, tools = build_task(llm_cfg["models"]["toy"], llm_cfg, 0)
    m = tools.model
    sp = {s: f"sp{i + 1}" for i, s in enumerate(m.species)}
    exp_none = {**EXP_NONE, "measure": [sp["P"]]}
    exp_up = {**EXP_UP, "intervention": {"type": "initial", "species": sp["M"], "factor": 5.0},
              "measure": [sp["P"]]}
    client = ScriptedClient([
        [{"type": "text", "text": "Plan."}],
        [_call(1, "sensitivity", candidate={k: v for k, v in exp_up.items() if k != "reason"})],
        [_call(2, "choose_experiment", **exp_none)],
        [_call(3, "choose_experiment", **exp_up)],
        [_call(4, "finish", reason="enough")],
    ])
    monkeypatch.setattr(la, "make_client", lambda role_cfg: client)
    s = run_one(llm_cfg, "toy", "llm_anon", "full_budget", 0, tmp_path, verbose=False)
    assert s["n_experiments"] == 2
    d = tmp_path / "toy" / "llm_anon" / "full_budget" / "run0"
    lines = [json.loads(x) for x in (d / "log.jsonl").read_text().splitlines()]
    # the lab got real names ...
    assert lines[1]["record"]["experiment"]["intervention"]["species"] == "M"
    assert lines[1]["record"]["experiment"]["measure"] == ["P"]
    # ... the LLM never saw one (prompts and tool results)
    seen = json.dumps([c["messages"] for c in client.calls] + [c["system"] for c in client.calls])
    for real in list(m.species) + list(m.param_ids):
        for q in (f'"{real}"', f"'{real}'", f'\\"{real}\\"'):
            assert q not in seen, q
    assert '\\"sp1\\"' in seen and '\\"par1\\"' in seen
def _curriculum_setup(llm_cfg, monkeypatch, replies):
    import afr.curriculum as cur
    llm_cfg["models"]["toy_b"] = dict(llm_cfg["models"]["toy"])
    llm_cfg["split"] = {"train": ["toy"], "test": ["toy_b"]}
    client = ScriptedClient(replies)
    monkeypatch.setattr(la, "make_client", lambda role_cfg: client)
    monkeypatch.setattr(cur, "make_client", lambda role_cfg: client)
    return client


ONE_MODEL = [
    [{"type": "text", "text": "Plan."}],
    [_call(1, "choose_experiment", **EXP_NONE)],
    [_call(2, "finish", reason="enough")],
]


def test_each_learning_agent_keeps_its_own_lessons(llm_cfg, tmp_path, monkeypatch):
    """Regression: llm_nosens used to read the main agent's lesson files."""
    from afr.curriculum import run_curriculum
    upd = lambda text: [[_call(9, "update_lessons", votes=[], new_lessons=[text])]]
    _curriculum_setup(llm_cfg, monkeypatch, ONE_MODEL + upd("MAIN") + ONE_MODEL
                      + ONE_MODEL + upd("NOSENS") + ONE_MODEL)
    run_curriculum(llm_cfg, "llm", "full_budget", 0, tmp_path, verbose=False)
    rows = run_curriculum(llm_cfg, "llm_nosens", "full_budget", 0, tmp_path, verbose=False)
    assert (tmp_path / "strategy" / "full_budget" / "run0" / "after_toy.json").exists()
    own = tmp_path / "strategy" / "llm_nosens" / "full_budget" / "run0" / "after_toy.md"
    assert "NOSENS" in own.read_text() and "MAIN" not in own.read_text()
    assert rows[1]["strategy_used"].strip() == "- (score 1) NOSENS"


def test_two_pass_agent_trains_twice(llm_cfg, tmp_path, monkeypatch):
    from afr.curriculum import run_curriculum
    first = [[_call(9, "update_lessons", votes=[], new_lessons=["FIRST"])]]
    second = [[_call(9, "update_lessons", votes=[{"id": 1, "vote": 1, "why": "worked again"}],
                     new_lessons=[])]]
    client = _curriculum_setup(llm_cfg, monkeypatch,
                               ONE_MODEL + first + ONE_MODEL + second + ONE_MODEL)
    rows = run_curriculum(llm_cfg, "llm_2pass", "full_budget", 0, tmp_path, verbose=False)
    assert [r["agent"] for r in rows] == ["llm_2pass_pass1", "llm_2pass", "llm_2pass"]
    d = tmp_path / "strategy" / "llm_2pass" / "full_budget" / "run0"
    assert (d / "after_toy_pass1.json").exists() and (d / "after_toy.json").exists()
    # pass 2 planner read pass 1's lesson; test model got the score-2 lesson
    assert "FIRST" in client.calls[4]["messages"][0]["content"]
    assert rows[2]["strategy_used"].strip() == "- (score 2) FIRST"
    assert len(run_curriculum(llm_cfg, "llm_2pass", "full_budget", 0, tmp_path, verbose=False)) == 3


def test_anon_agent_hides_names(llm_cfg, tmp_path, monkeypatch):
    """llm_anon: the LLM sees sp1/sp2 and par1..par4; the lab gets real names."""
    up = {"intervention": {"type": "initial", "species": "sp1", "factor": 5.0},
          "measure": ["sp2"], "n_points": 10, "spacing": "even", "reason": "raise sp1"}
    client = ScriptedClient([
        [{"type": "text", "text": "Plan."}],
        [_call(1, "sensitivity")],
        [_call(2, "choose_experiment", **{**up, "measure": ["sp1"]})],   # hidden -> error
        [_call(3, "choose_experiment", **up)],
        [_call(4, "finish", reason="enough")],
    ])
    monkeypatch.setattr(la, "make_client", lambda role_cfg: client)
    s = run_one(llm_cfg, "toy", "llm_anon", "full_budget", 0, tmp_path, verbose=False)
    assert s["n_experiments"] == 1
    sent = json.dumps([c["messages"] for c in client.calls] + [c["system"] for c in client.calls])
    for real in ("k_tx", "d_m", "k_tl", "d_p", '"M"', '"P"'):
        assert real not in sent, real
    assert "par1" in sent and "sp2" in sent
    err = client.calls[3]["messages"][-1]["content"][0]
    assert err["is_error"] is True and "sp1" in err["content"]
    run_dir = tmp_path / "toy" / "llm_anon" / "full_budget" / "run0"
    line = json.loads((run_dir / "log.jsonl").read_text().splitlines()[0])
    assert line["record"]["experiment"]["intervention"]["species"] == "M"
    assert line["record"]["experiment"]["measure"] == ["P"]


def test_anonymiser_text_and_overlap():
    a = la.Anonymiser(["MAPK", "MAPK_PP"], ["k1"])
    assert a.hide_text("cannot measure MAPK_PP or MAPK") == "cannot measure sp2 or sp1"
    assert a.reveal(a.hide({"MAPK_PP": [1], "k1": "MAPK"})) == {"MAPK_PP": [1], "k1": "MAPK"}


def test_anon_reflector_sees_hidden_names(llm_cfg, tmp_path, monkeypatch):
    from afr.curriculum import run_curriculum
    exp = {**EXP_NONE, "measure": ["sp2"]}
    one = [[{"type": "text", "text": "Plan."}], [_call(1, "choose_experiment", **exp)],
           [_call(2, "finish", reason="enough")]]
    client = _curriculum_setup(llm_cfg, monkeypatch, one + [[_call(9, "update_lessons", votes=[],
                                                                     new_lessons=["L"])]] + one)
    run_curriculum(llm_cfg, "llm_anon", "full_budget", 0, tmp_path, verbose=False)
    refl = client.calls[3]["messages"][0]["content"]
    assert "sp2" in refl and '"P"' not in refl
    assert (tmp_path / "strategy" / "llm_anon" / "full_budget" / "run0" / "after_toy.json").exists()
