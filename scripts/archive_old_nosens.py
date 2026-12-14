"""One-off fix (Yigit, 2026-12-14): in repeat 1 the "no uncertainty tool" agent
(llm_nosens) read the main agent's lesson files instead of learning its own.
Move those repeat-1 results aside so that run.py redoes them with the fixed code.

Moves results/m3/<model>/llm_nosens/<stop>/run0 -> results/m3_old_nosens/<model>/llm_nosens/<stop>/run0
Nothing is deleted. Safe to run again: a marker file stops a second move, so the
new, correct results are never moved away.
"""

import shutil
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else "results/m3")
marker = root / "old_nosens_run1_moved.txt"
if marker.exists():
    print(f"already done earlier ({marker}); nothing to move")
    sys.exit(0)
dest_root = root.parent / (root.name + "_old_nosens")
moved = 0
for d in sorted(root.glob("*/llm_nosens/*/run0")):
    dest = dest_root / d.relative_to(root)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(d), str(dest))
    moved += 1
marker.write_text(f"moved {moved} folders to {dest_root}\n", encoding="utf-8")
print(f"moved {moved} old llm_nosens repeat-1 folders to {dest_root}")
