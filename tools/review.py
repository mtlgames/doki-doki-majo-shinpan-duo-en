"""Independent per-batch review through the review agent (docs/decisions.md D8, via the skill's review_agent.py).

    python -X utf8 tools/review.py NAME bNNN [bNNN ...] [--spec codex] [--no-fix]
    python -X utf8 tools/review.py NAME bNNN [bNNN ...] --verdict-only   rewrite the verdict from the existing report
                                                     (after fixing failed FIX rows by hand; no agent run)

1. `batches.py pairs` -> work/review/NAME.txt (merged batches: the English comes from script/).
2. Prompt = docs/reviewer-brief.md + the pairs path -> review_agent.py -> work/review/NAME.report.md.
3. `FIX<TAB>id<TAB>English` lines -> work/review/NAME.fix.tsv -> `batches.py fix ... --since work/review/NAME.txt`.
4. Minor issues -> docs/polish.md (`- [ ] id - note`, deferred to the polish pass).
5. work/review/NAME.verdict: `BATCHES ...`, `OPEN n` (Critical/Important not fixed: fix failed its checks or the
   reviewer gave no FIX line). tools/check_phase6.py needs `OPEN 0` for every batch.
Exit 0 when OPEN is 0.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]


def section(report, name):
    m = re.search(rf"^#+\s*{name}\b.*?$(.*?)(?=^#+\s|\Z)", report, re.M | re.S)
    return m.group(1) if m else ""


ID = r"[^\s`|*,]+\.dat:[0-9A-Fa-f]+(?::[A-Za-z]\w*)?|arm9\.bin:0x[0-9A-Fa-f]+"


def issue_ids(text):
    """The id opening each issue line (bullet, numbered or table row). Reviewers shorten ids and drop the kind
    (`18_00/00_005.dat:029A`); match them to full ids with same_id()."""
    return [m.group(1) for m in re.finditer(
        rf"^\s*[-*\d.|]*\s*\**`?({ID})`?\**\s*[-:—|,]", text, re.M)]


def unparsed(text):
    """Issue lines of a Critical/Important section that name no id: a report whose issues can't be matched must not
    pass as clean. Skips "None", prose and table header/separator rows."""
    lines = text.splitlines()
    bad = []
    for n, ln in enumerate(lines):
        s = ln.strip()
        if not re.match(r"([-*]|\d+[.)]|\|)\s*", s) or re.fullmatch(r"\|?[\s:|-]+\|?", s):
            continue
        if s.startswith("|") and n + 1 < len(lines) and re.fullmatch(r"\|?[\s:|-]+\|?", lines[n + 1].strip()):
            continue  # a table's header row
        if re.sub(r"[-*|.`\s()]", "", s).lower() in ("none", "na", "nothing"):
            continue
        if not re.search(ID, s):
            bad.append(s)
    return bad


def same_id(full, short):
    """full id is the issue's short form: equal, a path suffix, or either without the entry kind (":msg")."""
    base = full.rsplit(":", 1)[0] if re.search(r"\.dat:[0-9A-Fa-f]+:\w+$", full) else full
    return any(f == short or f.endswith("/" + short) for f in (full, base))


def unfixed(serious, fixed_ids):
    """Serious issue ids with no FIX row. Reviewers shorten ids in the issue list (codex: `17/03_2_000.dat:00F9:msg`
    for `Script/ScriptCharaData/Chapter05/17/03_2_000.dat:00F9:msg`, or without the kind), so a FIX id that is the
    full form of the issue id counts."""
    return {s for s in serious if not any(same_id(f, s) for f in fixed_ids)}


def main(argv):
    verdict_only = "--verdict-only" in argv
    argv = [a for a in argv if a != "--verdict-only"]
    spec = "codex"
    if "--spec" in argv:
        i = argv.index("--spec")
        spec = argv[i + 1]
        del argv[i:i + 2]
    nofix = "--no-fix" in argv
    argv = [a for a in argv if a != "--no-fix"]
    name, batches = argv[0], argv[1:]
    rev = ROOT / "work/review"
    rev.mkdir(parents=True, exist_ok=True)
    pairs = rev / f"{name}.txt"
    report = rev / f"{name}.report.md"
    if not verdict_only:
        if subprocess.run(PY + ["tools/batches.py", "pairs", *batches, "--out", f"work/review/{name}.txt"], cwd=ROOT).returncode:
            return 2
        brief = (ROOT / "docs/reviewer-brief.md").read_text(encoding="utf-8")
        prompt = (f"{brief}\n\n## Dispatch\nRepository root: {ROOT.as_posix()}\n"
                  f"Pairs file: {pairs.as_posix()} (read ALL of it, in parts, to its `## END` line)\n"
                  f"Also read: {ROOT.as_posix()}/glossary.md and {ROOT.as_posix()}/docs/style-reference.md\n"
                  "Reply with only the report in the format above (Issues / Assessment / Fixes).\n")
        r = subprocess.run(PY + [str(Path(SKILL) / "scripts/review_agent.py"), spec, "--out", str(report)],
                           input=prompt.encode("utf-8"), cwd=ROOT)
        if r.returncode or not report.exists():
            print(f"{name}: review failed (exit {r.returncode})")
            return 2
    text = report.read_text(encoding="utf-8")
    fixes = [line.split("\t", 2)[1:] for line in text.splitlines() if line.startswith("FIX\t") and line.count("\t") >= 2]
    # reviewers sometimes drop the entry kind (":msg") from an id
    fixes = [[i.strip().strip("`") + (":msg" if re.search(r"\.dat:[0-9A-Fa-f]+$", i.strip().strip("`")) else ""), e]
             for i, e in fixes]
    serious = set(issue_ids(section(text, "Critical")) + issue_ids(section(text, "Important")))
    fixed_ids = {f[0].strip() for f in fixes}
    open_ = len(unfixed(serious, fixed_ids))
    if verdict_only:  # report already applied: open = serious issues with no FIX row + FIX rows not in script/
        sys.path.append(str(ROOT / "tools"))
        import batches as B
        idx = B.index()
        missing = [i for i, e in fixes if (idx.get(i.strip()) or {}).get("en", "") != e.rstrip("\r\n")]
        open_ += len(missing)
        if missing:
            print(f"{name}: FIX rows not in script/: {' '.join(i.strip() for i in missing)}")
        (rev / f"{name}.verdict").write_text(f"BATCHES {' '.join(batches)}\nOPEN {open_}\n", encoding="utf-8", newline="\n")
        print(f"{name}: OPEN {open_} (verdict only)")
        return 0 if open_ == 0 else 1
    if fixes and not nofix:
        fix_tsv = rev / f"{name}.fix.tsv"
        fix_tsv.write_text("".join(f"{i.strip()}\t{e.rstrip(chr(13) + chr(10))}\n" for i, e in fixes), encoding="utf-8", newline="\n")
        r = subprocess.run(PY + ["tools/batches.py", "fix", f"work/review/{name}.fix.tsv", "--since", f"work/review/{name}.txt"],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        print(r.stdout[-3000:])
        if r.returncode:
            # apply the rows that pass; only the failing ones stay open (for the controller to fix by hand)
            bad = {m.group(1) for m in re.finditer(
                r"^\s+(\S+?\.dat:[0-9A-Fa-f]+:\w+|arm9\.bin:0x[0-9A-Fa-f]+):", r.stdout, re.M)} & fixed_ids
            good = [(i, e) for i, e in fixes if i.strip() not in bad]
            if bad and good:
                (rev / f"{name}.fix.ok.tsv").write_text("".join(f"{i.strip()}\t{e.rstrip(chr(13) + chr(10))}\n" for i, e in good),
                                                        encoding="utf-8", newline="\n")
                r = subprocess.run(PY + ["tools/batches.py", "fix", f"work/review/{name}.fix.ok.tsv", "--since",
                                         f"work/review/{name}.txt"], cwd=ROOT, capture_output=True, text=True,
                                   encoding="utf-8")
                print(r.stdout[-1500:])
            open_ += len(bad) if bad and not r.returncode else len(fixed_ids)
            if bad:
                print(f"{name}: failing FIX rows (still open): {' '.join(sorted(bad))}")
    elif fixes:
        open_ += len(fixed_ids)
    minors = [m for m in issue_ids(section(text, "Minor"))]
    if minors:
        lines = [ln.strip() for ln in section(text, "Minor").splitlines() if ln.strip().lstrip("-* ").split(" ", 1)[0].strip("`") in minors]
        with open(ROOT / "docs/polish.md", "a", encoding="utf-8", newline="\n") as f:
            for ln in lines:
                f.write(f"- [ ] {ln.lstrip('-* ').strip()} ({name})\n")
    (rev / f"{name}.verdict").write_text(f"BATCHES {' '.join(batches)}\nOPEN {open_}\n", encoding="utf-8", newline="\n")
    print(f"{name}: {len(fixes)} fixes, {len(minors)} minors, OPEN {open_}")
    return 0 if open_ == 0 else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
