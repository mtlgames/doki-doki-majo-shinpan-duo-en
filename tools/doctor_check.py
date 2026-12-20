"""Phase 0 check: run the skill's doctor.py with the guard canary and the smoke route.

    python -X utf8 tools/doctor_check.py

A plain command line with no "$(...)" in it, so it runs the same from bash, PowerShell or cmd.exe
(harnesses re-run docs/status.json checks through cmd.exe, which leaves "$(...)" unexpanded).
Exits with doctor.py's exit code.
"""
import os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skill import SCRIPTS  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = "rom/Doki Doki Majo Shinpan Duo (Japan).nds"
EMU = os.path.join(SCRIPTS, "emu.py").replace("\\", "/")
# doctor.py runs --smoke through git's sh, so POSIX quoting here.
SMOKE = f"python -X utf8 '{EMU}' '{ROM}' --out work/qa/smoke --route tools/routes/boot.txt --smoke"

if __name__ == "__main__":
    sys.exit(subprocess.call(
        [sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "doctor.py"), ".", "--guard", "--smoke", SMOKE],
        cwd=REPO))
