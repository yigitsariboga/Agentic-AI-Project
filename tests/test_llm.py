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


def test_tool_loop_limit_keeps_tools_list_constant():
    """Regression: changing the tools list mid-conversation makes the API reject
    the earlier thinking blocks (HTTP 400). The list must stay the same; after
    the limit, only final tools run and others get an error result."""
    think = {"type": "thinking", "thinking": "", "signature": "sig"}
    echo = {"type": "tool_use", "id": "x", "name": "echo", "input": {}}
    final = {"type": "tool_use", "id": "f", "name": "final", "input": {}}
    client = ScriptedClient([[think, echo], [think, echo], [think, echo], [think, final]])
    ran = []

    def execute(name, inp):
        ran.append(name)
        return {"done": True} if name == "final" else {}

    tools = [{"name": "echo"}, {"name": "final"}]
    _, msgs = tool_loop(client, UsageMeter(), "executor", "sys",
                        [{"role": "user", "content": "go"}], tools, execute,
                        max_calls=2, final_tools=[{"name": "final"}])
    assert all(c["tools"] == tools for c in client.calls)   # never changes
    assert ran == ["echo", "echo", "final"]                  # 3rd echo refused
    refused = msgs[6]["content"][0]
    assert refused["is_error"] is True and "limit" in refused["content"]


def test_tool_loop_stops_after_grace_rounds():
    echo = {"type": "tool_use", "id": "x", "name": "echo", "input": {}}
    client = ScriptedClient([[echo]] * 10)
    tool_loop(client, UsageMeter(), "executor", "sys", [{"role": "user", "content": "go"}],
              [{"name": "echo"}], lambda n, i: {}, max_calls=2, grace_rounds=2)
    assert len(client.calls) == 4    # 2 allowed + 2 grace rounds, then stop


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


def test_signin_clash_is_retried(monkeypatch):
    """Two windows renewing the shared sign-in at once: the loser retries."""
    import anthropic
    from anthropic.lib.credentials import WorkloadIdentityError
    import afr.llm as L

    calls = {"n": 0, "clients": 0}

    class FakeResp:
        content, stop_reason, usage = [], "end_turn", None

    class FakeMessages:
        def create(self, **kw):
            calls["n"] += 1
            if calls["n"] == 1:
                raise WorkloadIdentityError("user_oauth refresh failed (HTTP 400): invalid_grant")
            return FakeResp()

    class FakeAnthropic:
        def __init__(self, **kw):
            calls["clients"] += 1
            self.messages = FakeMessages()

    monkeypatch.setattr(anthropic, "Anthropic", FakeAnthropic)
    monkeypatch.setattr(L.time, "sleep", lambda s: None)
    c = L.AnthropicClient()
    r = c.chat("sys", [{"role": "user", "content": "hi"}])
    assert r.stop_reason == "end_turn" and calls["n"] == 2 and calls["clients"] == 2
