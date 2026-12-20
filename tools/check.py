"""One-command check: every test plus the text lint. The pre-commit hook runs this.

    python -X utf8 tools/check.py

Exits non-zero on the first failing step. Steps that have nothing to check yet
(no tests/ folder, no tools/batches.py) are skipped with a note.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(label, cmd):
    print(f"== {label}: {' '.join(cmd)}", flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        print(f"FAIL: {label} (exit {r.returncode})")
        sys.exit(r.returncode)


def main():
    py = [sys.executable, "-X", "utf8"]
    if (ROOT / "rom").is_dir() and any((ROOT / "rom").iterdir()):
        run("rom", py + ["tools/check_rom.py"])
    else:
        print("== rom: no dump in rom/ (clone without the ROM), skipped")
    if (ROOT / "tests").is_dir() and any((ROOT / "tests").glob("test_*.py")):
        run("tests", py + ["-m", "pytest", "-q", "tests"])
    else:
        print("== tests: none yet, skipped")
    if (ROOT / "tools" / "batches.py").is_file() and (ROOT / "work" / "tl").is_dir():
        run("batches", py + ["tools/batches.py", "check"])
    else:
        print("== batches: no batches yet, skipped")
    print("check: OK")


if __name__ == "__main__":
    main()
