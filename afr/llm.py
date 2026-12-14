"""Thin connection layer to the language model, with token and dollar logging.

Every LLM role (planner, executor, reflector) talks to a model only through
`LLMClient.chat(...)`, so the model can be changed per role in the config file
(e.g. Claude Haiku 5.5 for all roles, or Sonnet 5.5 for the reflector).

* `AnthropicClient` calls Claude through the official `anthropic` Python SDK.
  Sign-in: run `ant auth login` once (browser sign-in, no API key in any file);
  the SDK finds the stored sign-in by itself. An ANTHROPIC_API_KEY environment
  variable also works.
* `ScriptedClient` returns pre-written answers. It is used by the tests, so the
  test suite never spends money and never needs a network connection.
* `UsageMeter` adds up tokens and dollars per role and stops the run if a
  dollar limit from the config is passed.
"""

from __future__ import annotations

import json
import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable

# US dollars per million tokens (input, output), Anthropic API list prices,
# checked 2026-12-13. Cache reads cost 0.1x and cache writes 1.25x the input price.
PRICES_PER_MTOK: dict[str, tuple[float, float]] = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
}
CACHE_READ_FACTOR = 0.1
CACHE_WRITE_FACTOR = 1.25


class BudgetExceeded(RuntimeError):
    """Raised when the dollar limit for LLM calls (config `llm.max_usd`) is passed."""


@dataclass
class UsageMeter:
    """Tokens and dollars spent, per role. Saved with every run."""
    max_usd: float | None = None
    by_role: dict[str, dict[str, float]] = field(default_factory=dict)

    @staticmethod
    def cost(model: str, usage: dict) -> float:
        if model not in PRICES_PER_MTOK:
            raise KeyError(f"no price known for model '{model}': add it to PRICES_PER_MTOK")
        p_in, p_out = PRICES_PER_MTOK[model]
        return (usage.get("input_tokens", 0) * p_in
                + usage.get("cache_read_input_tokens", 0) * p_in * CACHE_READ_FACTOR
                + usage.get("cache_creation_input_tokens", 0) * p_in * CACHE_WRITE_FACTOR
                + usage.get("output_tokens", 0) * p_out) / 1e6

    def add(self, role: str, model: str, usage: dict) -> None:
        r = self.by_role.setdefault(role, {"calls": 0, "input_tokens": 0, "output_tokens": 0,
                                           "cache_read_input_tokens": 0,
                                           "cache_creation_input_tokens": 0, "usd": 0.0})
        r["calls"] += 1
        for k in ("input_tokens", "output_tokens", "cache_read_input_tokens",
                  "cache_creation_input_tokens"):
            r[k] += int(usage.get(k) or 0)
        r["usd"] += self.cost(model, usage)
        if self.max_usd is not None and self.total_usd > self.max_usd:
            raise BudgetExceeded(f"LLM spending ${self.total_usd:.4f} passed the limit "
                                 f"${self.max_usd:.2f} (config llm.max_usd)")

    @property
    def total_usd(self) -> float:
        return sum(r["usd"] for r in self.by_role.values())

    def to_dict(self) -> dict:
        return {"total_usd": round(self.total_usd, 6),
                "by_role": {k: {**v, "usd": round(v["usd"], 6)} for k, v in self.by_role.items()}}

    def restore(self, d: dict | None) -> None:
        if d:
            self.by_role = {k: dict(v) for k, v in d.get("by_role", {}).items()}


@dataclass
class Reply:
    """One model answer in plain Python form (easy to save as JSON)."""
    content: list[dict]          # blocks: {"type": "text"|"tool_use"|"thinking", ...}
    stop_reason: str
    usage: dict

    @property
    def text(self) -> str:
        return "\n".join(b["text"] for b in self.content if b.get("type") == "text")

    @property
    def tool_calls(self) -> list[dict]:
        return [b for b in self.content if b.get("type") == "tool_use"]


class LLMClient:
    model: str = "?"

    def chat(self, system: str, messages: list[dict], tools: list[dict] | None = None,
             max_tokens: int = 4000) -> Reply:
        raise NotImplementedError


class AnthropicClient(LLMClient):
    """Claude through the official SDK. `effort`: low | medium | high."""

    def __init__(self, model: str = "claude-haiku-5-5", effort: str | None = None,
                 max_retries: int = 4, timeout: float = 300.0):
        import anthropic  # imported here so tests run without the package
        self._anthropic = anthropic
        self._max_retries, self._timeout = max_retries, timeout
        self.client = anthropic.Anthropic(max_retries=max_retries, timeout=timeout)
        self.model = model
        self.effort = effort
        try:
            from anthropic.lib.credentials import WorkloadIdentityError
            self._signin_error: type[BaseException] | None = WorkloadIdentityError
        except ImportError:                      # older SDK without browser sign-in
            self._signin_error = None

    def chat(self, system, messages, tools=None, max_tokens=4000) -> Reply:
        kwargs: dict[str, Any] = dict(model=self.model, max_tokens=max_tokens, system=system,
                                      messages=messages,
                                      # cache the long, unchanging start of the conversation
                                      cache_control={"type": "ephemeral"})
        if tools:
            kwargs["tools"] = tools
        if self.effort:
            kwargs["output_config"] = {"effort": self.effort}
        resp = self._create_with_signin_retry(kwargs)
        content = [b.model_dump(exclude_none=True) for b in resp.content]
        usage = resp.usage.model_dump(exclude_none=True) if resp.usage else {}
        if resp.stop_reason == "refusal":
            raise RuntimeError(f"model refused the request: {getattr(resp, 'stop_details', None)}")
        return Reply(content, resp.stop_reason, usage)


    # Several windows share one browser sign-in (one credentials file). When its
    # short-lived token runs out, two processes can renew it at the same moment;
    # the slower one then holds an already-replaced refresh token and gets
    # "invalid_grant". By then the file already holds the new token, so waiting
    # a little and building a fresh client (which re-reads the file) fixes it.
    SIGNIN_RETRIES = 6

    def _create_with_signin_retry(self, kwargs: dict):
        for attempt in range(self.SIGNIN_RETRIES + 1):
            try:
                return self.client.messages.create(**kwargs)
            except self._anthropic.AuthenticationError as e:
                raise RuntimeError(
                    "Claude sign-in not found or expired. In PowerShell run:  ant auth login"
                ) from e
            except Exception as e:
                if (self._signin_error is None or not isinstance(e, self._signin_error)
                        or attempt == self.SIGNIN_RETRIES):
                    raise
                wait = random.uniform(5, 20) * (attempt + 1)
                print(f"  (sign-in token renewal clashed with another window: {e}; "
                      f"retrying in {wait:.0f} s)", flush=True)
                time.sleep(wait)
                self.client = self._anthropic.Anthropic(max_retries=self._max_retries,
                                                        timeout=self._timeout)
        raise AssertionError("unreachable")


class ScriptedClient(LLMClient):
    """Test double: returns the given replies in order (each a list of blocks)."""

    def __init__(self, replies: list[list[dict]], model: str = "claude-haiku-5-5"):
        self.replies = list(replies)
        self.model = model
        self.calls: list[dict] = []

    def chat(self, system, messages, tools=None, max_tokens=4000) -> Reply:
        self.calls.append({"system": system, "messages": json.loads(json.dumps(messages)),
                           "tools": tools})
        if not self.replies:
            raise RuntimeError("ScriptedClient ran out of replies")
        blocks = self.replies.pop(0)
        stop = "tool_use" if any(b["type"] == "tool_use" for b in blocks) else "end_turn"
        return Reply(blocks, stop, {"input_tokens": 1000, "output_tokens": 100})


def make_client(role_cfg: dict) -> LLMClient:
    """Build the client for one role from the config, e.g. {model: claude-haiku-5-5}."""
    provider = role_cfg.get("provider", "anthropic")
    if provider == "anthropic":
        return AnthropicClient(role_cfg.get("model", "claude-haiku-5-5"), role_cfg.get("effort"))
    raise ValueError(f"unknown LLM provider '{provider}'")


def tool_loop(client: LLMClient, meter: UsageMeter, role: str, system: str,
              messages: list[dict], tools: list[dict],
              execute: Callable[[str, dict], dict], max_calls: int,
              on_reply: Callable[[Reply], None] | None = None,
              max_tokens: int = 4000,
              final_tools: list[dict] | None = None,
              grace_rounds: int = 2) -> tuple[Reply, list[dict]]:
    """Let the model call tools until it answers without a tool call.

    `execute(name, input)` runs one tool and returns a JSON-able dict; an
    `{"done": True}` key in a result ends the loop right after that tool.
    After `max_calls` tool calls the model is told to finish: from then on only
    `final_tools` are executed (others get an error result), for at most
    `grace_rounds` more replies. The tools list sent to the API never changes
    within one conversation: changing it invalidates the model's earlier
    thinking blocks (HTTP 400 "Invalid signature in thinking block").
    Returns the last reply and the full message list.
    """
    allowed_after = {t["name"] for t in final_tools or []}
    n_calls, extra = 0, 0
    while True:
        reply = client.chat(system, messages, tools or None, max_tokens)
        meter.add(role, client.model, reply.usage)
        if on_reply:
            on_reply(reply)
        messages.append({"role": "assistant", "content": reply.content})
        calls = reply.tool_calls
        if not calls:
            return reply, messages
        over = n_calls >= max_calls
        results, done = [], False
        for c in calls:
            n_calls += 1
            if over and c["name"] not in allowed_after:
                names = ", ".join(sorted(allowed_after)) or "no tools"
                out = {"error": f"tool-call limit ({max_calls}) reached for this step; "
                                f"only these tools may be used now: {names}"}
            else:
                try:
                    out = execute(c["name"], c.get("input") or {})
                except Exception as e:  # a tool must never crash the run
                    out = {"error": f"{type(e).__name__}: {e}"}
            done = done or bool(out.get("done"))
            results.append({"type": "tool_result", "tool_use_id": c["id"],
                            "content": json.dumps(out), **({"is_error": True} if "error" in out else {})})
        messages.append({"role": "user", "content": results})
        if done:
            return reply, messages
        if over:
            extra += 1
            if extra >= grace_rounds:
                return reply, messages
        if n_calls >= max_calls:
            names = ", ".join(sorted(allowed_after)) or "no tools"
            messages[-1]["content"].append(
                {"type": "text",
                 "text": f"You have used the maximum of {max_calls} tool calls for this step. "
                         f"Give your final answer now (allowed: {names})."})
