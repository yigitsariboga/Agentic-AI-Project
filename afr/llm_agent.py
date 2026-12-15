"""The LLM agent: planner, executor and reflector.

* Planner   - reads the task and strategy.md once at the start of a model and
              writes a short plan.                               (Q2: timing open)
* Executor  - before every experiment it may call `sensitivity` and `simulate`
              (free) as often as it likes, then calls `choose_experiment` or
              `finish`. ReAct style: think, use a tool, look at the result, repeat.
* Reflector - after each training model, reads what happened and rewrites
              strategy.md (lessons for the next model). Frozen on test models.

Decision Q1-B (Yigit): the executor only chooses experiments. Buying, fitting
and the stopping rule are done by the runner, the same as for every baseline,
so the comparison is fair. The executor may still stop early with `finish`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

from . import llm_tools as T
from .anonymize import Identity, Namer
from .llm import LLMClient, UsageMeter, make_client, tool_loop
from .tools import AgentTools


def _short(x, nd=3):
    """Round numbers inside nested lists/dicts to keep prompts small."""
    if isinstance(x, float):
        return float(f"{x:.{nd}g}")
    if isinstance(x, list):
        return [_short(v, nd) for v in x]
    if isinstance(x, dict):
        return {k: _short(v, nd) for k, v in x.items()}
    return x


# --------------------------------------------------------------------- prompts
SYSTEM_COMMON = """You are a scientist calibrating a biological ODE model.
A hidden "true" system follows the same equations as your model, but your
parameter values start wrong (each up to 10x too high or too low). You can buy
noisy experiments (about 10% measurement noise) with a limited budget. After
every experiment, a program fits all parameters to all data bought so far.
Goal: end with parameter values as close as possible to the true ones, using
the budget wisely. Experiments that change the system (raise a starting amount,
knock a species down) often reveal parameters that a plain run cannot.
Only some species can be measured; interventions may still target hidden ones.
"""

PLANNER_SYSTEM = SYSTEM_COMMON + """
Your role: PLANNER. Write a short experiment plan (at most 12 lines) for this
model: which experiments to buy first and why, which species and time spacing
to use, and how to split the budget. Use the lessons in the strategy notes if
they apply. Do not call tools; answer with the plan only.
"""

EXECUTOR_SYSTEM_NOSENS = SYSTEM_COMMON + """
Your role: EXECUTOR. At each step choose the next experiment. You may first
call `simulate` (predict a planned experiment with the current estimate; free).
Then call `choose_experiment` with one experiment, or `finish` if no affordable
experiment would still help. Keep your thinking short.
"""

EXECUTOR_SYSTEM = SYSTEM_COMMON + """
Your role: EXECUTOR. At each step choose the next experiment. You may first
call `sensitivity` (which parameters are still uncertain; give a `candidate`
to see how much a planned experiment would help) and `simulate` (predict a
planned experiment with the current estimate). Both are free. Then call
`choose_experiment` with one experiment, or `finish` if no affordable
experiment would still help. Keep your thinking short.
"""


def _task_text(tools: AgentTools, names=Identity) -> str:
    return json.dumps(names.anon(_short(tools.task_description())), indent=1)


class Anonymiser:
    """Hides the model's species and parameter names from the LLM (memorisation
    check, proposal): species become sp1, sp2, ... and parameters par1, par2, ...
    in model order. Everything the LLM reads goes through `hide`, every experiment
    it writes goes through `reveal`, so the lab and the runner only see real names."""

    def __init__(self, species: list[str], params: list[str]):
        self.to_anon = {n: f"sp{i + 1}" for i, n in enumerate(species)}
        self.to_anon.update({n: f"par{i + 1}" for i, n in enumerate(params)})
        self.to_real = {v: k for k, v in self.to_anon.items()}
        # longest names first, so "MAPK_PP" is replaced before "MAPK"
        self._pattern = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(
            re.escape(n) for n in sorted(self.to_anon, key=len, reverse=True)) + r")(?![A-Za-z0-9_])")

    def _map(self, x, table: dict):
        if isinstance(x, dict):
            return {table.get(k, k) if isinstance(k, str) else k: self._map(v, table)
                    for k, v in x.items()}
        if isinstance(x, list):
            return [self._map(v, table) for v in x]
        if isinstance(x, str):
            return table.get(x, x)
        return x

    def hide(self, x):
        return self._map(x, self.to_anon)

    def reveal(self, x):
        return self._map(x, self.to_real)

    def hide_text(self, text: str) -> str:
        """Names inside free text (e.g. an error message from the lab)."""
        return self._pattern.sub(lambda m: self.to_anon[m.group(1)], text)


class LLMAgent:
    """Implements the runner's agent interface: next_experiment(tools, step)."""

    name = "llm"

    def __init__(self, llm_cfg: dict, strategy: str = "", clients: dict | None = None,
                 meter: UsageMeter | None = None):
        self.cfg = llm_cfg
        self.strategy = strategy.strip()
        roles = llm_cfg.get("roles", {})
        self.clients: dict[str, LLMClient] = clients or {
            r: make_client(roles.get(r, llm_cfg.get("default", {})))
            for r in ("planner", "executor")}
        self.meter = meter or UsageMeter(llm_cfg.get("max_usd"))
        self.max_tool_calls = int(llm_cfg.get("max_tool_calls_per_step", 6))
        self.use_sensitivity = bool(llm_cfg.get("use_sensitivity", True))  # ablation switch
        self.plan: str | None = None
        self.history: list[dict] = []      # one entry per bought experiment
        self.finished: str | None = None
        self.last_step_log: dict = {}
        self.plan_log: dict | None = None
        self.anonymise = bool(llm_cfg.get("anonymise", False))   # llm_anon
        self.anon: Anonymiser | None = None

    # ---------------------------------------------------------------- state
    def state(self) -> dict:
        """Everything needed to resume (saved next to the run's log)."""
        st = {"plan": self.plan, "history": self.history, "finished": self.finished,
              "usage": self.meter.to_dict()}
        if self.plan_log:
            st["plan_log"] = self.plan_log
        if self.finished and self.last_step_log.get("finish_reason"):
            # the step that ended with `finish` buys nothing, so it has no log.jsonl line
            st["finish_step_log"] = self.last_step_log
        return st

    def restore(self, st: dict) -> None:
        self.plan = st.get("plan")
        self.history = st.get("history", [])
        self.finished = st.get("finished")
        self.plan_log = st.get("plan_log")
        self.meter.restore(st.get("usage"))

    def _hide(self, tools: AgentTools, x):
        if not self.anonymise:
            return x
        if self.anon is None:
            self.anon = Anonymiser(tools.model.species, tools.model.param_ids)
        return self.anon.hide(x)

    def _task(self, tools: AgentTools) -> str:
        return json.dumps(_short(self._hide(tools, tools.task_description())), indent=1)

    # -------------------------------------------------------------- planner
    def _strategy_block(self) -> str:
        return ("Strategy notes from earlier models:\n" + self.strategy) if self.strategy \
            else "Strategy notes from earlier models: (none yet)"

    def make_plan(self, tools: AgentTools) -> str:
        client = self.clients["planner"]
        msg = (f"{self._strategy_block()}\n\nTask:\n{self._task(tools)}\n\n"
               "Write the plan.")
        calls: list[dict] = []
        reply, _ = tool_loop(client, self.meter, "planner", PLANNER_SYSTEM,
                             [{"role": "user", "content": msg}], [], lambda n, i: {}, 0,
                             on_reply=lambda r: calls.append(call_record(client.model, r)),
                             max_tokens=2000)
        self.plan = reply.text.strip()
        self.plan_log = {"calls": calls}
        return self.plan

    # ------------------------------------------------------------- executor
    def observe(self, rec: dict, fit: dict) -> None:
        """Called by the runner after it bought the experiment and refitted."""
        self.history[-1].update({
            "cost": rec["cost"], "remaining_budget": rec["remaining_budget"],
            "fit": {k: fit[k] for k in ("max_relative_change", "chi2_per_point",
                                         "starts_agreeing") if k in fit},
            "data": {"times": _short(rec["times"]), "values": _short(rec["values"])},
        })

    def _step_prompt(self, tools: AgentTools, step: int) -> str:
        past = []
        for i, h in enumerate(self.history):
            entry = {"step": i, "experiment": h["experiment"], "reason": h.get("reason"),
                     "cost": h.get("cost"), "fit_after": h.get("fit")}
            if i == len(self.history) - 1:     # full data only for the latest one
                entry["data"] = h.get("data")
            past.append(entry)
        return (f"{self._strategy_block()}\n\nTask:\n{self._task(tools)}\n\n"
                f"Plan:\n{self.plan}\n\n"
                f"Experiments so far:\n{json.dumps(past, indent=1) if past else '(none)'}\n\n"
                f"Current parameter estimate:\n{json.dumps(self._hide(tools, tools.params_dict()))}\n\n"
                f"Step {step}. Budget left: {tools.lab.remaining:g} of {tools.lab.budget:g}. "
                "Choose the next experiment.")

    def next_experiment(self, tools: AgentTools, step: int) -> dict | None:
        if self.finished:
            return None
        if self.plan is None:
            self.make_plan(tools)
        lab = tools.lab
        if lab.remaining < lab.cost_per_experiment + lab.cost_per_point:
            self.finished = "budget"
            return None
        chosen: dict = {}
        nm = self._names_for(tools)

        hide = lambda x: self._hide(tools, x)                         # noqa: E731
        reveal = (lambda x: self.anon.reveal(x)) if self.anonymise else (lambda x: x)  # noqa: E731
        err_text = (lambda e: self.anon.hide_text(str(e))) if self.anonymise else str  # noqa: E731
        hide(None)                                    # builds the name table if needed

        def execute(name: str, inp: dict) -> dict:
            # the LLM speaks neutral names when anonymised; the program uses real ones
            return nm.anon(_execute(name, nm.real(inp)))

        def _execute(name: str, inp: dict) -> dict:
            if name == "sensitivity" and self.use_sensitivity:
                cand = inp.get("candidate")
                return _short(hide(tools.sensitivity(reveal(cand) if cand else cand)))
            if name == "simulate":
                exp = {k: v for k, v in inp.items() if k != "reason"}
                out = tools.simulate(reveal(exp))
                if isinstance(out.get("error"), str):
                    out = {**out, "error": err_text(out["error"])}
                return _short(hide(out))
            if name == "choose_experiment":
                exp = {k: v for k, v in inp.items() if k != "reason"}
                try:
                    lab.check(reveal(exp))
                except (ValueError, KeyError, TypeError) as e:
                    return {"error": err_text(e)}
                chosen["exp"], chosen["reason"] = exp, inp.get("reason", "")
                return {"done": True, "cost": lab.cost(reveal(exp))}
            if name == "finish":
                chosen["finish"] = inp.get("reason", "")
                return {"done": True}
            return {"error": f"unknown tool '{name}'"}

        calls: list[dict] = []
        client = self.clients["executor"]
        before = self.meter.total_usd
        reply, msgs = tool_loop(
            client, self.meter, "executor",
            EXECUTOR_SYSTEM if self.use_sensitivity else EXECUTOR_SYSTEM_NOSENS,
            [{"role": "user", "content": self._step_prompt(tools, step)}],
            ([T.SENSITIVITY] if self.use_sensitivity else [])
            + [T.SIMULATE, T.CHOOSE_EXPERIMENT, T.FINISH], execute,
            self.max_tool_calls, on_reply=lambda r: calls.append(call_record(client.model, r)),
            final_tools=[T.CHOOSE_EXPERIMENT, T.FINISH])
        self.last_step_log = {"tool_calls": [c["name"] for m in msgs if m["role"] == "assistant"
                                             for c in m["content"] if c.get("type") == "tool_use"],
                              "usd": self.meter.total_usd - before,
                              # everything after the step prompt: the model's text and
                              # tool calls, and what each tool answered (for the viewer)
                              "conversation": conversation_log(msgs[1:]),
                              "calls": calls}
        if "finish" in chosen:
            self.finished = chosen["finish"] or "agent finished"
            self.last_step_log["finish_reason"] = self.finished
            return None
        if "exp" not in chosen:
            # The model ran out of tool calls without choosing: stop rather than guess.
            self.finished = "no experiment chosen"
            self.last_step_log["finish_reason"] = self.finished
            return None
        # history keeps what the LLM wrote (hidden names); the lab gets real names
        self.history.append({"experiment": chosen["exp"], "reason": chosen["reason"]})
        self.last_step_log["reason"] = chosen["reason"]
        return reveal(chosen["exp"])


def call_record(model: str, reply) -> dict:
    """Tokens and dollars of one LLM call."""
    u = {k: int(reply.usage.get(k) or 0) for k in
         ("input_tokens", "output_tokens", "cache_read_input_tokens",
          "cache_creation_input_tokens")}
    return {"model": model, **u, "usd": round(UsageMeter.cost(model, reply.usage), 7),
            "stop_reason": reply.stop_reason}


def conversation_log(msgs: list[dict]) -> list[dict]:
    """Plain copy of the executor's messages: text, thinking, tool calls, tool results.
    Encrypted thinking signatures are dropped (useless to read, large)."""
    out = []
    for m in msgs:
        content = m["content"]
        if isinstance(content, str):
            out.append({"role": m["role"], "content": [{"type": "text", "text": content}]})
            continue
        blocks = []
        for b in content:
            t = b.get("type")
            if t == "text":
                blocks.append({"type": "text", "text": b.get("text", "")})
            elif t == "thinking":
                blocks.append({"type": "thinking", "text": b.get("thinking", "")})
            elif t == "tool_use":
                blocks.append({"type": "tool_use", "name": b.get("name"), "id": b.get("id"),
                               "input": b.get("input")})
            elif t == "tool_result":
                blocks.append({"type": "tool_result", "id": b.get("tool_use_id"),
                               "content": b.get("content"),
                               **({"is_error": True} if b.get("is_error") else {})})
        out.append({"role": m["role"], "content": blocks})
    return out


def load_strategy(path: str | Path) -> str:
    if not path:
        return ""
    p = Path(path)
    return p.read_text(encoding="utf-8") if p.exists() else ""


def numpy_free(x):
    """json.dumps helper for numpy values."""
    if isinstance(x, np.generic):
        return x.item()
    raise TypeError(type(x))


# ------------------------------------------------------------------ reflector
# Q4-D (Yigit): scored lessons (in the style of ExpeL). Every lesson has a score
# that starts at 1. After each training model the reflector, who sees the true
# result, votes on every lesson: +1 helped, -1 misled, 0 did not apply. It may
# reword or merge lessons and add new ones. A lesson whose score falls to 0 is
# moved to "removed lessons" (kept for the paper, never shown to the agent).
# The planner and executor read the active lessons, highest score first.

REFLECTOR_SYSTEM = SYSTEM_COMMON + """
Your role: REFLECTOR. A calibration task on one training model has just ended.
You see what the agent did and how well it went (including the true score).
Update the lesson list that the planner and executor will read on the NEXT,
different model, by calling `update_lessons` once:
- vote on EVERY current lesson: +1 if following it helped in this run, -1 if
  it misled the agent or this run contradicts it, 0 if it did not apply;
- optionally reword a lesson (keep its id) or merge two (vote -1 on the one
  you fold into the other and reword the other);
- add new lessons (at most 3) learned from this run.
Lessons must be general advice on experiment design (which kinds of
experiments, species, time spacing, budget splits), not facts about this
model's parameter names or values: the next model is different.
"""

UPDATE_LESSONS = {
    "name": "update_lessons",
    "description": "Vote on every current lesson, optionally reword some, add new ones.",
    "input_schema": {
        "type": "object",
        "properties": {
            "votes": {"type": "array", "items": {
                "type": "object",
                "properties": {"id": {"type": "integer"},
                               "vote": {"type": "integer", "enum": [-1, 0, 1]},
                               "why": {"type": "string"},
                               "new_text": {"type": "string",
                                            "description": "Optional rewording."}},
                "required": ["id", "vote", "why"], "additionalProperties": False}},
            "new_lessons": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["votes", "new_lessons"], "additionalProperties": False},
}


def active_lessons(lessons: list[dict]) -> list[dict]:
    act = [l for l in lessons if not l.get("removed")]
    return sorted(act, key=lambda l: (-l["score"], l["id"]))


def render_strategy(lessons: list[dict]) -> str:
    """What the planner and executor read (removed lessons are left out)."""
    return "\n".join(f"- (score {l['score']}) {l['text']}" for l in active_lessons(lessons))


def render_strategy_file(lessons: list[dict]) -> str:
    """strategy.md for people: active lessons, then the removed ones with reasons."""
    out = ["# Lessons (read by the planner and executor, best first)", ""]
    out += [f"- [id {l['id']}, score {l['score']}] {l['text']}" for l in active_lessons(lessons)]
    gone = [l for l in lessons if l.get("removed")]
    if gone:
        out += ["", "# Removed lessons (not shown to the agent)", ""]
        out += [f"- [id {l['id']}, removed after {l['removed']}] {l['text']} "
                f"(why: {l.get('why', '')})" for l in gone]
    return "\n".join(out) + "\n"


def apply_update(lessons: list[dict], update: dict, model_name: str,
                 max_active: int) -> list[dict]:
    """Apply the reflector's votes; pure function, easy to test."""
    lessons = [dict(l) for l in lessons]
    by_id = {l["id"]: l for l in lessons if not l.get("removed")}
    for v in update.get("votes", []):
        l = by_id.get(v.get("id"))
        if l is None:
            continue
        l["score"] += int(v.get("vote", 0))
        if v.get("new_text"):
            l["text"] = v["new_text"].strip()
        l.setdefault("history", []).append({"after": model_name, "vote": v.get("vote"),
                                            "why": v.get("why", "")})
        if l["score"] <= 0:
            l["removed"], l["why"] = model_name, v.get("why", "")
    next_id = max([l["id"] for l in lessons], default=0) + 1
    for text in update.get("new_lessons", [])[:3]:
        if text.strip():
            lessons.append({"id": next_id, "text": text.strip(), "score": 1,
                            "added": model_name})
            next_id += 1
    # Line cap: drop the lowest-scored active lessons (oldest first on ties).
    act = active_lessons(lessons)
    for l in act[max_active:]:
        l["removed"], l["why"] = model_name, "over the lesson limit (lowest score)"
    return lessons


def reflection_input(summary: dict, steps: list[dict], sees_truth: bool) -> dict:
    """What the reflector is shown about a finished training run."""
    exps = [{"step": s["step"], "experiment": s["record"]["experiment"],
             "reason": (s.get("agent_log") or {}).get("reason"), "cost": s["record"]["cost"],
             "fit_after": {k: s["fit"].get(k) for k in ("max_relative_change", "chi2_per_point")}}
            for s in steps]
    out = {
        "model_size": {"n_parameters": summary["n_params"]},
        "plan": summary.get("plan"),
        "experiments": exps,
        "stop_reason": summary["stop_reason"],
        "budget_used": f"{summary['budget_used']:g} of {summary['budget']:g}",
        "still_uncertain_parameters_at_end": len(summary.get("not_identifiable_fim", [])),
    }
    if sees_truth:
        # Q3: training models only - the true answer, like a practice exam's key.
        out["score"] = {
            "parameter_error_start": round(summary["param_error_initial"], 3),
            "parameter_error_end": round(summary["param_error_final"], 3),
            "meaning": "mean |log10(estimate/true)| over learnable parameters: "
                       "0 = perfect, 1 = off by 10x on average",
            "prediction_error_new_experiments_start": round(summary["heldout_error_initial"], 3),
            "prediction_error_new_experiments_end": round(summary["heldout_error_final"], 3),
        }
        if steps:
            out["parameter_error_after_each_step"] = [round(s["param_error"], 3) for s in steps]
    return _short(out)


def reflect(client: LLMClient, meter: UsageMeter, lessons: list[dict], summary: dict,
            steps: list[dict], sees_truth: bool, model_name: str,
            max_active: int = 25, anon: "Anonymiser | None" = None) -> tuple[list[dict], dict]:
    """Return the updated lesson list and the reflector's raw update.
    `anon` (llm_anon): the reflector sees hidden names too."""
    current = [{"id": l["id"], "score": l["score"], "text": l["text"]}
               for l in active_lessons(lessons)]
    info = reflection_input(summary, steps, sees_truth)
    msg = (f"Current lessons:\n{json.dumps(current, indent=1) if current else '(none yet)'}\n\n"
           f"What happened on this training model:\n"
           f"{json.dumps(anon.hide(info) if anon else info, indent=1)}\n\n"
           "Call update_lessons.")
    got: dict = {}

    def execute(name, inp):
        if name != "update_lessons":
            return {"error": f"unknown tool '{name}'"}
        missing = {l["id"] for l in current} - {v.get("id") for v in inp.get("votes", [])}
        if missing:
            return {"error": f"vote on every lesson; missing ids: {sorted(missing)}"}
        got.update(inp)
        return {"done": True}

    tool_loop(client, meter, "reflector", REFLECTOR_SYSTEM,
              [{"role": "user", "content": msg}], [UPDATE_LESSONS], execute, 3,
              max_tokens=3000, final_tools=[UPDATE_LESSONS])
    if not got:   # the model never gave a valid update: keep the lessons unchanged
        return lessons, {"error": "no valid update"}
    return apply_update(lessons, got, model_name, max_active), got
