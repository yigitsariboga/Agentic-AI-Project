import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture
def cfg():
    c = yaml.safe_load((ROOT / "configs" / "m1.yaml").read_text(encoding="utf-8"))
    for m in c["models"].values():
        m["file"] = str(ROOT / m["file"])
    return c


@pytest.fixture
def toy(cfg):
    from afr.model import ODEModel, load_sbml
    return ODEModel(load_sbml(cfg["models"]["toy"]["file"]), 50)
