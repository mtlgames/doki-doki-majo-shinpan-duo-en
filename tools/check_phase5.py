"""Phase 5 done-when check: width gate (boxes.py) + engine spike tests.

    python -X utf8 tools/check_phase5.py

Runs cleanly under cmd.exe and PowerShell with no $SKILL or $(...) expansion needed.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import export_boxes  # noqa: E402
from skill import SKILL  # noqa: E402


def main():
    py = [sys.executable, "-X", "utf8"]
    nrows, nw = export_boxes.export()
    print(f"== export: {nrows} rows, {nw} char widths", flush=True)

    boxes_py = Path(SKILL) / "scripts" / "boxes.py"
    cmd = py + [str(boxes_py), "work/qa/text.tsv", "docs/boxes.tsv", "--root", "."]
    print(f"== boxes.py: {' '.join(cmd)}", flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        return r.returncode

    cmd2 = py + ["-m", "pytest", "-q", "tests/test_engine_spike.py"]
    print(f"== engine spike tests: {' '.join(cmd2)}", flush=True)
    r2 = subprocess.run(cmd2, cwd=ROOT)
    if r2.returncode != 0:
        return r2.returncode

    print("phase5 check: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
