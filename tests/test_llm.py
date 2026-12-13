"""LLM connection layer: cost counting and the tool-calling loop (no network)."""

import pytest

from afr.llm import BudgetExceeded, ScriptedClient, UsageMeter, tool_loop


def test_cost_haiku():
    usage = {"input_tokens": 1_000_000, "output_tokens": 1_000_000}
    assert UsageMeter.cost("claude-haiku-5-5", usage) == pytest.approx(0.60)
    cached = {"cache_read_input_tokens": 1_000_000}
    assert UsageMeter.cost("claude-haiku-5-5", cached) == pytest.approx(0.01)


def test_meter_limit():
    m = UsageMeter(max_usd=0.001)
    m.add("planner", "claude-haiku-5-5", {"input_tokens": 1000, "output_tokens": 100})
    assert m.by_role["planner"]["calls"] == 1
    with pytest.raises(BudgetExceeded):
        m.add("planner", "claude-haiku-5-5", {"input_tokens": 100_000})


def test_tool_loop_runs_tools_then_stops():
    client = ScriptedClient([
        [{"type": "text", "text": "check"},
         {"type": "tool_use", "id": "a", "name": "echo", "input": {"x": 1}}],
        [{"type": "text", "text": "final"}],
    ])
    seen = []

    def execute(name, inp):
        seen.append((name, inp))
        return {"ok": inp["x"]}

    meter = UsageMeter()
    reply, msgs = tool_loop(client, meter, "executor", "sys",
                            [{"role": "user", "content": "go"}], [{"name": "echo"}],
                            execute, max_calls=5)
    assert reply.text == "final"
    assert seen == [("echo", {"x": 1})]
    assert msgs[2]["content"][0]["tool_use_id"] == "a"
    assert meter.by_role["executor"]["calls"] == 2


def test_tool_loop_call_limit_removes_tools():
    call = {"type": "tool_use", "id": "x", "name": "echo", "input": {}}
    client = ScriptedClient([[call], [call], [{"type": "text", "text": "ok"}]])
    reply, _ = tool_loop(client, UsageMeter(), "executor", "sys",
                         [{"role": "user", "content": "go"}], [{"name": "echo"}],
                         lambda n, i: {}, max_calls=2)
    assert reply.text == "ok"
    assert client.calls[-1]["tools"] is None      # tools taken away after the limit


def test_tool_error_is_reported_not_raised():
    client = ScriptedClient([
        [{"type": "tool_use", "id": "a", "name": "bad", "input": {}}],
        [{"type": "text", "text": "sorry"}],
    ])

    def execute(name, inp):
        raise ValueError("boom")

    _, msgs = tool_loop(client, UsageMeter(), "executor", "sys",
                        [{"role": "user", "content": "go"}], [{"name": "bad"}], execute, 3)
    assert msgs[2]["content"][0]["is_error"] is True
