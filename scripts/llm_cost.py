"""Total LLM cost of a results folder (agent runs + reflector calls).

    python scripts/llm_cost.py results/m3
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else "results/m3")
by_agent = defaultdict(float)
n_runs = defaultdict(int)
for p in root.rglob("summary.json"):
    if p.parent == root:
        continue
    s = json.loads(p.read_text(encoding="utf-8"))
    if s.get("llm_cost_usd"):
        by_agent[s["agent"]] += s["llm_cost_usd"]
        n_runs[s["agent"]] += 1
reflector = sum(json.loads(p.read_text(encoding="utf-8"))["usage"]["total_usd"]
                for p in (root / "strategy").rglob("after_*.json")) if (root / "strategy").exists() else 0.0
for a, usd in sorted(by_agent.items()):
    print(f"{a:16s} {n_runs[a]:4d} model runs  ${usd:8.4f}  (${usd / n_runs[a]:.4f} per run)")
print(f"{'reflector':16s}                  ${reflector:8.4f}")
print(f"{'TOTAL':16s}                  ${sum(by_agent.values()) + reflector:8.4f}")
