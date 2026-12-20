"""Land translated batches: merge, propagate repeats, then review each group of 4 (docs/status.md landing recipe).

    python -X utf8 tools/land.py bNNN [bNNN ...] [--no-review]

Batches must already pass `batches.py check`. Groups are 4 consecutive batches named rNNN after the first one
(tools/review.py writes work/review/rNNN.verdict; OPEN 0 closes them). Reviews of different groups run in parallel.
Exit 0 when every merge succeeded and every review closed with OPEN 0.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]


def main(argv):
    review = "--no-review" not in argv
    batches = sorted(a for a in argv if a.startswith("b"))
    if not batches:
        print(__doc__)
        return 2
    if subprocess.run(PY + ["tools/batches.py", "merge", *batches], cwd=ROOT).returncode:
        return 1
    if subprocess.run(PY + ["tools/batches.py", "propagate"], cwd=ROOT).returncode:
        return 1
    if not review:
        return 0
    groups = [batches[i:i + 4] for i in range(0, len(batches), 4)]
    procs = []
    for g in groups:
        name = "r" + g[0][1:]
        log = open(ROOT / "work/review" / f"{name}.log", "w", encoding="utf-8")
        procs.append((name, subprocess.Popen(PY + ["tools/review.py", name, *g], cwd=ROOT, stdout=log,
                                             stderr=subprocess.STDOUT), log))
    rc = 0
    for name, p, log in procs:
        p.wait()
        log.close()
        verdict = ROOT / "work/review" / f"{name}.verdict"
        print(f"{name}: exit {p.returncode}; " + (verdict.read_text(encoding="utf-8").replace("\n", " ")
                                                   if verdict.exists() else "no verdict"))
        rc |= p.returncode != 0
    return rc


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
