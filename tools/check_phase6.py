"""Phase 6 (Translate) done-when, one command (exit 0 only when all hold):

1. `tools/batches.py lint`: every JP entry has English that passes every check (or a script/keep_jp.txt reason),
   D12 repeats match; `batches.py final`: every batch's shipped English passes the per-batch check.
2. Story pass: `qa_gate.py check work/qa/story/manifest.tsv work/qa/story/verdicts` (every chapter has a clean
   review of its current text: `tools/story.py finish` writes verdicts only for those).
3. Reviewer pass: every batch in work/tl has a review report work/review/<pairs>.txt.verdict with no open
   Critical/Important (file holds the line `OPEN 0`).
4. Graphics: docs/graphics-rows.tsv lists every survey row of docs/re/graphics.md with status `redrawn` or `kept`.

No `$(...)` or `$SKILL`: runs under cmd.exe too (the harness re-runs it).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402


def run(args):
    print("$", " ".join(str(a) for a in args), flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT).returncode


def main():
    failed = []
    if run(["tools/batches.py", "lint"]):
        failed.append("batches.py lint")
    if run(["tools/batches.py", "final"]):
        failed.append("batches.py final (each batch's shipped English, checked per batch)")
    manifest = ROOT / "work/qa/story/manifest.tsv"
    if run(["tools/story.py", "status"]):
        failed.append("story pass freshness (tools/story.py status)")
    if not manifest.exists() or run([Path(SKILL) / "scripts/qa_gate.py", "check", manifest, ROOT / "work/qa/story/verdicts"]):
        failed.append("story pass (qa_gate.py check work/qa/story)")
    batches = sorted(p.stem for p in (ROOT / "work/tl").glob("b[0-9][0-9][0-9].tsv"))
    reviewed = set()
    for v in (ROOT / "work/review").glob("*.verdict"):
        text = v.read_text(encoding="utf-8")
        if "OPEN 0" in text.splitlines():
            for line in text.splitlines():
                if line.startswith("BATCHES "):
                    reviewed |= set(line.split()[1:])
    if missing := [b for b in batches if b not in reviewed]:
        failed.append(f"reviewer pass: {len(missing)} batches without a closed review ({' '.join(missing[:8])} ...)")
    rows = ROOT / "docs/graphics-rows.tsv"
    if not rows.exists():
        failed.append("graphics: docs/graphics-rows.tsv missing")
    else:
        todo = [line for line in rows.read_text(encoding="utf-8").splitlines()[1:]
                if line.strip() and line.split("\t")[-1].strip() not in ("redrawn", "kept")]
        if todo:
            failed.append(f"graphics: {len(todo)} rows not redrawn")
    print("\n".join(["FAIL: " + f for f in failed]) or "phase 6 OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
