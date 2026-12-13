"""Print the identifiable-parameter list of every model in a config.

    python scripts/identifiable_lists.py --config configs/m2.yaml
"""
import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from afr.identifiability import identifiable_parameters  # noqa: E402
from afr.runner import build_task  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--config", required=True)
args = ap.parse_args()
cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
for name, mcfg in cfg["models"].items():
    mcfg["file"] = str(ROOT / mcfg["file"])
    lab, _ = build_task(mcfg, cfg, run_seed=0)
    res = identifiable_parameters(lab.model, lab.intervenable, lab.measurable, lab.noise_sd)
    ids = res["identifiable"]
    not_ids = [p for p in lab.model.param_ids if p not in ids]
    print(f"{name}: {len(ids)}/{len(lab.model.param_ids)} identifiable")
    print(f"    identifiable: [{', '.join(ids)}]")
    print(f"    not:          [{', '.join(not_ids)}]")
