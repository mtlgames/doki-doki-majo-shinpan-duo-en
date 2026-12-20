"""One-command check: ROM hash, every test (identity, extract, engine spike, phase 6 story gate,
phase 7 build + romdiff + NitroFS leaf diff + graphics manifests), full text lint (batches.py lint),
and the box width gate (export_boxes.py + boxes.py). The pre-commit hook runs this.

    python -X utf8 tools/check.py

Exits non-zero on the first failing step. Steps that have nothing to check yet
(no tests/ folder, no tools/batches.py) are skipped with a note.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))


def run(label, cmd):
    print(f"== {label}: {' '.join(map(str, cmd))}", flush=True)
    r = subprocess.run(list(map(str, cmd)), cwd=ROOT)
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
    if (ROOT / "tools" / "batches.py").is_file() and (ROOT / "script").is_dir():
        run("lint", py + ["tools/batches.py", "lint"])
    else:
        print("== lint: no script/ yet, skipped")
    if (ROOT / "tools" / "export_boxes.py").is_file() and (ROOT / "docs" / "boxes.tsv").is_file():
        from skill import SKILL
        boxes_py = Path(SKILL) / "scripts" / "boxes.py"
        if boxes_py.is_file():
            run("export-boxes", py + ["tools/export_boxes.py"])
            run("boxes", py + [boxes_py, "work/qa/text.tsv", "docs/boxes.tsv", "--root", "."])
    print("check: OK")


if __name__ == "__main__":
    main()
