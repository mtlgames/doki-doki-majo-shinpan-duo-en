"""Phase 6 progress per batch: translated (out file, check ok), merged into script/, review group verdict.

    python -X utf8 tools/tl_status.py [--list STATE]

States: todo (no output), bad (output fails batches.py check), ready (checks ok, not merged), merged (in script/,
review not closed), closed (review verdict OPEN 0). Review groups are rNNN for bNNN..bNNN+3 (N = 1 mod 4).
--list STATE prints just the batch names in that state, space separated (for tools/land.py and dispatches).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import batches as B  # noqa: E402


def group(n):
    return f"r{4 * ((n - 1) // 4) + 1:03d}"


def verdicts():
    out = {}
    for f in (ROOT / "work/review").glob("r*.verdict"):
        text = f.read_text(encoding="utf-8")
        m = re.search(r"OPEN (\d+)", text)
        out[f.stem] = int(m.group(1)) if m else None
    return out


def main(argv):
    entries = B.index()
    terms = B.glossary()
    ver = verdicts()
    state = {}
    for tsv in B.existing():
        name = tsv.name[:4]
        ids = [r[0] for r in B.read_tsv(tsv)]
        merged = all(entries.get(i, {}).get("en") for i in ids if i in entries)
        if merged:
            v = ver.get(group(int(name[1:])))
            state[name] = "closed" if v == 0 else "merged"
        elif not B.read_out(name):
            state[name] = "todo"
        else:
            bad, _ = B.check_batch(name, entries, terms)
            state[name] = "bad" if bad else "ready"
    if "--list" in argv:
        want = argv[argv.index("--list") + 1]
        print(" ".join(n for n, s in state.items() if s == want))
        return 0
    for s in ("closed", "merged", "ready", "bad", "todo"):
        names = [n for n, x in state.items() if x == s]
        print(f"{s:7} {len(names):4}  {compress(names)}")
    open_groups = {g: v for g, v in sorted(ver.items()) if v}
    if open_groups:
        print("open review groups:", " ".join(f"{g}={v}" for g, v in open_groups.items()))
    return 0


def compress(names):
    nums = sorted(int(n[1:]) for n in names)
    runs, start = [], None
    for i, n in enumerate(nums):
        if start is None:
            start = n
        if i + 1 == len(nums) or nums[i + 1] != n + 1:
            runs.append(f"b{start:03d}" + (f"-b{n:03d}" if n != start else ""))
            start = None
    return " ".join(runs)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
